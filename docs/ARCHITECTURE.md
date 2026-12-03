# Arsitektur D4-AI Studio

## Gambaran

```
Browser (React)
  │  fetch JSON + EventSource
  ▼
FastAPI  ──►  SQLite (WAL)
  │              projects, stages, stage_versions, scenes, characters,
  │              assets, agent_runs, agent_logs, jobs, workflow_runs,
  │              providers, provider_secrets, settings, users
  ├─►  Worker (asyncio)  ──►  WorkflowEngine  ──►  Agents  ──►  Registry  ──►  Adapters
  ├─►  EventBus (SSE: /api/events)
  └─►  /media/projects  (berkas hasil render)
```

- **API** (`app/api/`) tipis: validasi Pydantic, panggil service, kembalikan JSON.
- **Worker** (`app/services/workflow/worker.py`) menjalankan satu job per proyek secara paralel
  sesuai `D4AI_WORKER_CONCURRENCY`; saat start, job yang tertinggal di-recover.
- **WorkflowEngine** (`app/services/workflow/engine.py`) mengatur urutan tahap, retry, review
  (`waiting_user`), `continue`, `cancel`, dan perbaikan otomatis setelah QC.
- **Agents** (`app/services/agents/`) sepuluh agent + `Finalizer`; tiap agent membaca keluaran tahap
  sebelumnya dan menulis data tahap serta aset.
- **Registry** (`app/services/registry.py`) memilih adapter berdasarkan mode, default per kategori,
  dan kesehatan adapter; `async resolve(...)` mengunci resource (mis. `local-llm`, `local-audio`).
- **Adapters** (`app/services/{llm,tts,stt,audio,image,video}/`) kontrak seragam:
  `Health`, `generate_structured`, `synthesize`, `transcribe`, `generate`, `animate`, `upscale`.
- **Render** (`app/services/render/`) bungkus FFmpeg: Ken Burns (`zoompan`), transisi (`xfade`),
  subtitle (`ass`), mixer (ducking musik di bawah suara), encode H.264/AAC.

## Alur data satu tahap

1. `POST /api/projects/{id}/stages/{key}/run` (atau `POST /api/workflow/start`) membuat `Job`.
2. Worker mengambil job, engine membuat `AgentRun`, lalu memanggil `Agent.execute(arc)`.
3. Agent meminta adapter lewat registry; adapter menulis berkas ke `data/projects/<id>/<kind>/`.
4. `project_service.add_asset(...)` mencatat `Asset` (versi, `is_current`, `meta.ai`).
5. Engine menyimpan `Stage.data` + `StageVersion`, menandai tahap hilir `stale`, dan
   memancarkan event `stage.updated`, `asset.created`, `agent.*`, `job.updated`.
6. Browser menerima event SSE dan me-refresh state.

## Tahap yang dikerjakan per scene

`images`, `animation`, `voice`, `audio` berjalan per scene dan mendukung regenerasi satu scene
(`POST /api/projects/{id}/scenes/{scene_id}/regenerate`) tanpa mengulang seluruh workflow.

## Mode operasi

| Mode | Perilaku |
|------|----------|
| `local` | hanya adapter lokal/prosedural |
| `free_cloud` | hanya adapter cloud free tier |
| `hybrid` | adapter lokal bila sehat; jika tidak, cloud |

Pemilihan akhir ada di registry, bukan di agent: agent hanya menyebut kategori (`llm`, `image`, ...).

## Keamanan

- Kunci API provider disimpan dengan Fernet (`cryptography`); master key di `data/.master_key`.
  Kunci tidak pernah dikirim kembali ke browser.
- Autentikasi opsional: aktif bila `D4AI_AUTH_PASSWORD` diisi atau ada baris `User`; JWT ditandatangani
  dengan kunci dari data dir. `/api/auth/*` dan `/api/health` publik.
- `/media/projects` memakai `storage.absolute()` yang menolak path traversal.

## Frontend

- `src/store.ts` — Zustand: bootstrap, katalog model/provider, proyek aktif, event SSE, toast.
- `src/api.ts` — pembungkus fetch dengan token.
- `src/components/ProjectLayout.tsx` — memuat proyek, pipeline 13 tahap, dan tombol aksi.
- `src/pages/` — 13 halaman: Dashboard, My Projects, Story, Character, Storyboard, Image, Animation,
  Audio, Video Editor, AI Agents, Model Library, API Manager, Settings.
- `src/components/{AssetPreview,JsonEditor,LogPanel}.tsx` — pratinjau aset, editor JSON, panel log.
