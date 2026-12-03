# D4-AI Studio

Aplikasi web pembuatan video AI 13 tahap: dari ide sampai video final 1280×720 24 fps (H.264/AAC),
dengan 10 agent, mode **Local AI / Free Cloud / Hybrid**, dan adapter model yang bisa diganti lewat registry.

Rencana dan kriteria ada di [`IMPLEMENTATION_PLAN.md`](IMPLEMENTATION_PLAN.md); riset ada di
[`RISET-ALTERNATIF-VIBLO-AI.md`](RISET-ALTERNATIF-VIBLO-AI.md).

```
backend/   FastAPI + SQLAlchemy + SQLite (WAL) + worker asyncio + SSE
frontend/  React + TypeScript + Vite + Tailwind + Zustand + @xyflow/react
scripts/   skrip bantu (mulai, cek lingkungan, unduh model)
docs/      arsitektur, sumber model, status
```

## 13 tahap

| # | Tahap | Agent |
|---|-------|-------|
| 1 | Buat Proyek | — (pengguna) |
| 2 | Ide | — (pengguna) |
| 3 | Riset | Story Researcher |
| 4 | Naskah | Script Writer |
| 5 | Storyboard | Storyboard Director |
| 6 | Karakter | Character Designer |
| 7 | Gambar | Image Generator |
| 8 | Animasi | Animation Director |
| 9 | Suara | Voice Director |
| 10 | Audio | Sound Designer |
| 11 | Edit | Video Editor |
| 12 | QC | Quality Control |
| 13 | Video Final | Finalizer |

## Menjalankan (pengembangan)

Prasyarat: Python 3.11+, Node 20+.

```bash
# 1. Backend
python3 -m venv .venv
.venv/bin/pip install -r backend/requirements.txt
.venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000 --app-dir backend

# 2. Frontend (terminal lain)
cd frontend
npm install
npm run dev            # http://localhost:5173, /api dan /media di-proxy ke :8000
```

Buka http://localhost:5173. Tanpa autentikasi (default), semua halaman langsung terbuka.

### Produksi (satu proses)

```bash
cd frontend && npm run build      # menghasilkan frontend/dist
cd .. && .venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000 --app-dir backend
```

Backend menyajikan `frontend/dist` sebagai SPA dan `/media/projects` sebagai berkas hasil render.

## Model lokal

Letakkan model di `$D4AI_DATA_DIR` (default `~/.d4-ai-studio`):

| Path | Isi |
|------|-----|
| `models/*.gguf` | model LLM untuk llama.cpp |
| `models/supertonic-3/` | 7 berkas model TTS Supertonic |
| `models/whisper-small-ct2/` | 4 berkas model STT Whisper |
| `llama.cpp/<build>/` | `llama-server` + pustakanya |

Rincian sumber dan lisensi: [`docs/MODEL_SOURCES.md`](docs/MODEL_SOURCES.md).
Tanpa model gambar/video, tahap 7 dan 8 memakai adapter prosedural (kartu teks dan Ken Burns)
yang ditandai jelas sebagai **bukan AI**.

## Konfigurasi

Semua variabel memakai prefiks `D4AI_`.

| Variabel | Default | Keterangan |
|----------|---------|-------------|
| `D4AI_DATA_DIR` | `~/.d4-ai-studio` | database, media, model, log |
| `D4AI_AUTH_PASSWORD` | kosong | isi untuk mengaktifkan login satu akun (JWT) |
| `D4AI_WORKER_CONCURRENCY` | `2` | jumlah job paralel |
| `D4AI_JOB_MAX_ATTEMPTS` | `3` | percobaan ulang job |
| `D4AI_LLM_AUTO_START` | `true` | jalankan `llama-server` otomatis |
| `D4AI_COMFYUI_URL` | `http://127.0.0.1:8188` | endpoint ComfyUI |

Mode operasi, default model per kategori, resolusi, transisi, gain audio, dan batas resource
diatur dari halaman **Settings** dan disimpan di database.

## Tes

```bash
cd backend && ../.venv/bin/python -m pytest -q        # 38 tes
cd frontend && npx tsc --noEmit && npm test           # 10 tes komponen
```

Uji kontrak terhadap backend yang sedang berjalan (butuh model lokal untuk uji TTS dan workflow):

```bash
D4AI_DATA_DIR=/tmp/d4ai-contract .venv/bin/uvicorn app.main:app --app-dir backend --port 8010
cd frontend && D4AI_CONTRACT_URL=http://127.0.0.1:8010 npx vitest run src/test/contract.test.ts
# tambahkan D4AI_CONTRACT_WORKFLOW=1 untuk workflow penuh sampai video final
```

## Status

Lihat [`docs/STATUS.md`](docs/STATUS.md).
