# D4-AI Studio — Rencana Implementasi

**Tanggal:** 3 Desember 2026
**Landasan:** `RISET-ALTERNATIF-VIBLO-AI.md` (riset 20 kemampuan, 6 kelas, analisis kandidat, biaya, 3 opsi arsitektur)
**Status dokumen:** keputusan teknologi + arsitektur + tahapan; followed by implementasi langsung.

---

## 1. Ringkasan

D4-AI Studio adalah workspace produksi animasi & video berbasis AI yang berjalan lokal. Pengguna memasukkan ide singkat; sistem menjalankan 10 agent nyata secara berurutan (riset → naskah → storyboard → karakter → gambar → animasi → suara → audio → edit → QC) dan menghasilkan video akhir (MP4) lengkap dengan narasi, SFX, musik latar, dan subtitle.

Prinsip yang dipegang:

1. **Agent benar-benar bekerja** — setiap agent memanggil layanan nyata (LLM, TTS, STT, image/video generator, DSP audio, FFmpeg) dan menyimpan artefak nyata. Tidak ada tombol palsu, tidak ada dummy data yang menyamarkan fitur yang belum ada.
2. **Transparan soal keterbatasan** — fitur yang butuh GPU, API key, atau berbayar ditandai jelas. Adapter yang belum bisa diuji ditulis tetapi diberi status "belum teruji".
3. **Tidak memaksa mengulang seluruh proses** — semua tahap punya versi; scene bisa diedit/di-regenerate satu per satu.
4. **Sederhana dulu** — stack yang lebih ringan dipilih bila setara hasilnya (SQLite, antrean in-process, tanpa Redis/Celery).

---

## 2. Keputusan teknologi

| Lapisan | Pilihan | Alasan | Alternatif yang ditolak |
|---|---|---|---|
| Backend | Python 3.11 + FastAPI + Pydantic v2 | Ekosistem AI/audio/video paling lengkap; satu bahasa untuk orkestrasi | Node.js (adapter AI lebih sedikit), Django (berat) |
| Database | SQLite + SQLAlchemy 2 | Tanpa server, file tunggal, cukup untuk satu pengguna lokal | PostgreSQL (butuh servis), JSON file (tanpa transaksi) |
| Antrean pekerjaan | Worker asyncio in-process + tabel `jobs` di SQLite | Tidak perlu Redis/Celery; status persisten; mudah di-debug | Celery+Redis (2 proses tambahan), RQ |
| Progres real-time | Server-Sent Events (SSE) | Satu arah (cukup untuk progres), otomatis reconnect, tanpa pustaka tambahan | WebSocket (dua arah tidak perlu), polling |
| Orkestrasi agent | Workflow engine sendiri (DAG tahap) | Kendali penuh atas versi, resume, dan antrean; LangGraph menambah dependensi tanpa fitur yang dipakai | LangGraph, n8n, Activepieces |
| Frontend | React 18 + TypeScript + Vite + Tailwind CSS + Zustand | SPA cepat, build statis bisa disajikan backend; tanpa SSR | Next.js (SSR tidak diperlukan), Vue |
| Node-based workflow | `@xyflow/react` | Graf tahap interaktif yang ringan | React Flow lama, custom canvas |
| Ikon | `lucide-react` | Konsisten, ringan | — |
| Video | FFmpeg (biner statis dari `imageio-ffmpeg`, atau FFmpeg sistem) | Satu alat untuk animasi kamera, transisi, mixing, subtitle, encode | Remotion (lisensi membatasi perusahaan >3 karyawan), MoviePy (lambat, abstraksi tipis) |
| LLM lokal | `llama.cpp` (server OpenAI-compatible) + model GGUF | CPU-only, quantization matang, ganti model = ganti file | Ollama (host terblokir di sandbox), transformers (berat) |
| TTS lokal | Supertonic 3 via `sherpa-onnx` (ONNX, CPU) | 31 bahasa termasuk Indonesia, RTF ±0,26 di 2 vCPU, lisensi model OpenRAIL-M | Kokoro (tanpa Indonesia), Piper `id_ID` (lisensi dataset tidak jelas), MMS-TTS `ind` (CC-BY-NC) |
| STT lokal | Whisper small (CTranslate2 int8) via `faster-whisper` | Timestamp per kata untuk subtitle; dipakai juga QC intelligibility | whisper.cpp (model tidak terjangkau di sandbox) |
| Image generation | Adapter: ComfyUI (lokal), Pollinations, HF Inference, fal.ai + renderer prosedural (non-AI) | ComfyUI GPL-3.0 adalah standar de facto; sisanya free tier | Stable Diffusion WebUI (AGPL, repo salah), API berbayar |
| Video generation (I2V/T2V) | Adapter: ComfyUI + Wan 2.2 TI2V-5B / LTX-2 (lokal), fal.ai; fallback animasi kamera Ken Burns via FFmpeg | Wan 2.2 Apache-2.0; 24 GB VRAM → hanya di mesin pengguna | HunyuanVideo 1.5 (pembatasan wilayah), MiniMax H3 (pembatasan wilayah) |
| Musik | Synth prosedural (numpy) + adapter ACE-Step via ComfyUI | ACE-Step Apache-2.0 tetapi butuh 8 GB VRAM | MusicGen (CC-BY-NC) |
| SFX | Synth prosedural (numpy DSP) + adapter model (MMAudio/HunyuanVideo-Foley via ComfyUI) | Tidak ada model SFX yang bisa dijalankan di CPU dengan lisensi komersial | AudioGen (CC-BY-NC) |
| Upscaling | Adapter Real-ESRGAN/SeedVR2 (lokal) + Lanczos via FFmpeg (non-AI) | SeedVR2 Apache-2.0 | — |
| Lip sync | Adapter MuseTalk (MIT) / LatentSync (Apache-2.0) via layanan lokal | Belum tersedia tanpa GPU | Wav2Lip (non-komersial) |
| Penyimpanan | Filesystem lokal (`data/`) | Sederhana, tanpa biaya | Object storage (R2/B2) — opsional kemudian |
| Rahasia (API key) | Fernet (AES-128-CBC + HMAC) dengan master key lokal | Key tidak pernah dikirim ke frontend; tersimpan terenkripsi | Plaintext (tidak aman), vault eksternal (berat) |
| Autentikasi | Opsional: satu akun lokal + JWT (PyJWT) | "Autentikasi lokal bila perlu" — default tanpa login | OAuth (berlebihan) |
| Pengujian | pytest (unit + integration), Vitest + `tsc` (frontend) | — | — |

### 2.1 Catatan lisensi yang memengaruhi pilihan

- **Supertonic 3**: kode contoh MIT; **bobot model OpenRAIL-M** (boleh komersial dengan pembatasan penggunaan). Ini yang dipakai.
- **Whisper**: MIT.
- **Qwen3-0.6B**: Apache-2.0.
- **llama.cpp**: MIT.
- **sherpa-onnx**: Apache-2.0.
- **ComfyUI**: GPL-3.0 — dipakai sebagai proses terpisah lewat HTTP; tidak digabung ke dalam kode.
- **Wan 2.2 TI2V-5B**: Apache-2.0. **LTX-2**: gratis di bawah $10 juta ARR.
- **Hindari untuk komersial** (tetap bisa dipasang, tetapi diberi label): FLUX.2 dev/klein 9B, F5-TTS, OmniVoice, MMS-TTS, Wav2Lip, MusicGen/AudioGen/MMAudio, HunyuanVideo 1.5, MiniMax H3.

---

## 3. Lingkungan sandbox dan status pengujian

Probe dilakukan 3 Desember 2026 di sandbox (Debian 12, 2 vCPU, ±3 GB RAM, 20 GB disk, tanpa GPU).

### 3.1 Jaringan

| Host | Status | Dampak |
|---|---|---|
| pypi.org, files.pythonhosted.org | 200 | Paket Python bisa dipasang |
| registry.npmjs.org | 200 | Paket npm bisa dipasang |
| api.github.com, github.com | 200 | Metadata repo & API bisa dibaca |
| release-assets.githubusercontent.com, raw.githubusercontent.com, objects.githubusercontent.com | 000 | **Aset GitHub Release dan raw file tidak bisa diunduh** |
| huggingface.co, hf-mirror.com | 000 | **Bobot model dari HF tidak bisa diunduh** |
| image/text.pollinations.ai, generativelanguage.googleapis.com, api.groq.com, api.cloudflare.com, ollama.com | 000 | **API cloud tidak bisa diuji** |

### 3.2 Komponen yang sudah diuji nyata di sandbox

| Komponen | Versi | Uji | Hasil |
|---|---|---|---|
| LLM lokal | llama.cpp build b11541 + Qwen3-0.6B Q4_K_M (397 MB) | `/v1/chat/completions`, JSON 3 scene | 172 token dalam ±7 dtk (±25 tok/dtk); JSON valid di dalam code fence → perlu ekstraksi JSON |
| TTS lokal | sherpa-onnx 2.0.3 + Supertonic 3 (145 MB, 10 speaker, 44,1 kHz) | Sintesis bahasa Indonesia & Inggris | RTF 0,26–0,29; intelligibility diverifikasi dengan STT (transkripsi kembali cocok, 1 kata meleset: "seekor" → "seikor") |
| STT lokal | faster-whisper 1.2.1 + Whisper small int8 (248 MB) | Transkripsi hasil TTS + timestamp kata | Bahasa terdeteksi benar (p=1,00); timestamp kata tersedia |
| FFmpeg | 9.0.2 (biner statis `imageio-ffmpeg`) | Filter & encoder | Tersedia: zoompan, xfade, subtitles, ass, drawtext, loudnorm, sidechaincompress, silencedetect, blackdetect, ebur128, amix, adelay, acrossfade; encoder libx264, aac |

### 3.3 Komponen yang belum bisa diuji di sandbox

Image generation AI, video generation AI (I2V/T2V), musik AI, SFX AI, upscaling AI, lip sync, dan semua API cloud (Gemini, Groq, Cloudflare, Pollinations, HF Inference, fal.ai, ElevenLabs, Google TTS). Untuk semuanya: **adapter ditulis, status "belum teruji"**, dan UI menampilkan kebutuhan hardware/API key/biaya.

### 3.4 Model yang dipasang di sandbox (di luar repo)

Lokasi: `~/.d4-ai-studio/` (tidak di-commit; berkas besar).

| Model | Sumber yang terjangkau | Verifikasi |
|---|---|---|
| Qwen3-0.6B-Q4_K_M.gguf | npm `tripilot-model-qwen` + `part-1..5` (potongan 80 MB) | SHA-256 tiap potongan dan hasil rakitan cocok dengan `provenance.json` |
| llama.cpp b11541 (ubuntu-x64) | npm `tripilot-runtime` | SHA-256 cocok dengan aset resmi `ggml-org/llama.cpp` release b11541 |
| Supertonic 3 (sherpa-onnx) | npm `@3sln/donki-lle-voice-multi{,-2,-3}` (potongan base64) | Ukuran tiap berkas cocok dengan manifes |
| Whisper small CT2 int8 | npm `@skillninja/shortmovie-telop-model-p0..p3` | SHA-256 `model.bin` cocok dengan `model.sha256` |

Di mesin pengguna, jalur utama adalah unduhan langsung dari GitHub Release/Hugging Face melalui `scripts/setup_models.py`. Jalur npm di atas dicatat sebagai fallback dan disimpan di `docs/MODEL_SOURCES.md`.

### 3.5 Temuan tambahan (sesi lanjutan, 3 Des 2026)

- **Git blob API sebagai jalur unduh ketiga.** Berkas yang tersimpan langsung di git (bukan LFS, ≤100 MB) dapat diambil lewat `api.github.com/repos/{owner}/{repo}/git/blobs/{sha}` meskipun `raw.githubusercontent.com` terblokir. Terbukti dengan 54 berkas suara Kokoro dari repo resmi `hexgrad/kokoro` dan `silero_vad.onnx` dari `snakers4/silero-vad`.
- **Kokoro-82M q8 (ekspor transformers.js)** dari mirror npm `kokoro-q8-shards` (hash `fbae9257…` cocok dengan dokumentasi paket; belum diverifikasi terhadap Hugging Face) + 54 suara resmi: sintesis bahasa Inggris berjalan di CPU (5,9 dtk audio dalam 4,5 dtk). Karena Supertonic 3 sudah mencakup Indonesia dan Inggris, Kokoro **tidak dijadikan adapter utama**; adapter Kokoro yang ada (sherpa-onnx) tetap berstatus *belum teruji*.
- **espeak-ng** melalui `espeakng-loader` (141 suara termasuk `id`) dan **Silero VAD** tersedia sebagai alat bantu murah untuk QC audio; keduanya tidak wajib.
- Struktur `espeak_VOICE` pada build `espeakng-loader` berukuran 40 byte (berbeda dari header yang umum), sehingga binding harus mengikuti layout yang teramati.

---

## 4. Arsitektur

```
┌───────────────────────────────────────────────────────────────────────────┐
│ Browser — React + Vite (SPA, dark UI)                                      │
│  13 halaman · timeline editor · node workflow · activity monitor          │
└───────────────┬───────────────────────────────────────────┬───────────────┘
                │ REST (JSON)                               │ SSE (/api/events)
┌───────────────▼───────────────────────────────────────────▼───────────────┐
│ FastAPI                                                                     │
│  api/        routers: projects, stages, scenes, agents, jobs, models,       │
│              providers, media, auth, settings, system                       │
│  services/                                                                 │
│   workflow/  engine (DAG 13 tahap), queue worker, resource manager         │
│   agents/    10 agent (Story Researcher … Quality Control)                  │
│   llm/ tts/ stt/ image/ video/ audio/ upscale/ lipsync/  (adapter)          │
│   render/    FFmpeg: animasi kamera, transisi, mixing, subtitle, encode     │
│   qc/        pemeriksaan hasil (aturan + STT + FFmpeg)                      │
│  core/       config, db, security (Fernet, JWT), events (SSE), storage     │
└───────┬───────────────────────────────┬───────────────────────┬────────────┘
        │                               │                       │
   SQLite (data/d4ai.db)        Filesystem (data/projects/…)   Proses lokal
   proyek, tahap, versi,        aset gambar/klip/audio/        llama-server,
   scene, agent run, log,       subtitle, video final          ComfyUI (opsional)
   job, provider, secret
```

### 4.1 Aliran data satu tahap

1. Workflow engine membuat `AgentRun` (status Pending) dan `Job` (Pending) untuk tahap yang siap.
2. Worker mengambil job, acquiring resource (`local-llm`, `local-audio`, `local-gpu`, `api:<provider>`).
3. Agent dijalankan: membaca input dari versi tahap sebelumnya, memanggil adapter, memvalidasi output dengan skema Pydantic.
4. Output disimpan sebagai `StageVersion` baru (immutable) + aset di filesystem; `AgentRun` → Completed; event dikirim lewat SSE.
5. Bila gagal: retry (maks 2×, backoff) lalu status Failed; tahap dependents tetap Pending; pengguna bisa mengulang dari tahap itu saja.

### 4.2 Struktur repository

```
love-letter/
├── IMPLEMENTATION_PLAN.md
├── RISET-ALTERNATIF-VIBLO-AI.md
├── README.md
├── .gitignore
├── backend/
│   ├── requirements.txt
│   ├── app/
│   │   ├── main.py                 # FastAPI app, router, static SPA
│   │   ├── core/                   # config, db, security, events, storage, logging
│   │   ├── models/                 # ORM: project, stage, scene, asset, agent, job, provider
│   │   ├── schemas/                # Pydantic: tahap, scene, karakter, adapter IO
│   │   ├── api/                    # routers
│   │   ├── services/
│   │   │   ├── registry.py         # katalog model + resolusi adapter
│   │   │   ├── llm/ tts/ stt/ image/ video/ audio/ upscale/ lipsync/
│   │   │   ├── render/             # FFmpeg
│   │   │   ├── agents/             # 10 agent
│   │   │   ├── qc/
│   │   │   └── workflow/           # engine, queue, resources
│   │   └── seed/                   # katalog model, provider, pengaturan default
│   └── tests/                      # unit + integration
├── frontend/
│   ├── package.json, vite.config.ts, tsconfig.json
│   └── src/
│       ├── api/ store/ components/ pages/ types/ lib/
├── scripts/                        # setup_models.py, run_dev.sh, run_prod.sh
└── docs/                           # MODEL_SOURCES.md, ARCHITECTURE.md, STATUS.md
```

---

## 5. Model data

| Tabel | Isi |
|---|---|
| `projects` | id, nama, ide, deskripsi, mode (`free_cloud`/`local`/`hybrid`), status, pengaturan, created/updated |
| `stages` | id, project_id, key (13 tahap), status, urutan, needs_approval |
| `stage_versions` | id, stage_id, version_no, data (JSON), catatan, dibuat_oleh, created_at — **immutable** |
| `scenes` | id, project_id, order_index, spec (JSON: naskah, shot, prompt, durasi, suara, SFX), status, revisi |
| `characters` | id, project_id, spec (JSON), revisi |
| `assets` | id, project_id, scene_id, kind (`image`/`clip`/`voice`/`sfx`/`music`/`subtitle`/`final`/`reference`), path, mime, meta, version_no, is_current, provider, model |
| `agent_runs` | id, project_id, stage_key, agent_key, status, input, output, error, attempt, started/finished |
| `agent_logs` | id, agent_run_id, project_id, level, pesan, created_at |
| `jobs` | id, project_id, kind, payload, status (`Pending`/`Running`/`Completed`/`Failed`/`Waiting for User`), resource, attempts, error, result, progress |
| `providers` | id, key, nama, kategori, base_url, enabled, is_default |
| `provider_secrets` | provider_id, ciphertext, hint (4 karakter terakhir) |
| `settings` | key, value (JSON) |
| `users` | id, username, password_hash (bcrypt/PBKDF2), created_at — hanya bila autentikasi diaktifkan |

### 5.1 Kontrak scene

```jsonc
{
  "id": "sc_01", "order": 1, "title": "…",
  "narration": "…", "dialogue": [{"character": "Luna", "line": "…"}],
  "visual": "…", "shot": {"composition": "…", "angle": "…", "movement": "…", "mood": "…", "lighting": "…"},
  "duration_sec": 6.0,
  "image_prompt": "…", "animation_prompt": "…",
  "voice": {"narrator": {"speaker": 0, "speed": 1.0}, "characters": {"Luna": {"speaker": 3, "speed": 1.05}}},
  "sfx": [{"cue": "rain", "at": 0.0, "gain": 0.6}],
  "subtitle": "…"
}
```

---

## 6. Alur 13 langkah dan 10 agent

| # | Tahap | Agent | Input | Output (tersimpan) | Layanan yang dipanggil |
|---|---|---|---|---|---|
| 1 | Buat proyek | — | nama, ide, mode | `projects` | — |
| 2 | Ide | — (input pengguna) | ide singkat | `stages.idea` | — |
| 3 | Riset | **Story Researcher** | ide, genre, audiens | konsep, logline, daya tarik, tone, referensi | LLM |
| 4 | Naskah | **Script Writer** | konsep | cerita, judul, daftar scene (narasi + dialog) | LLM |
| 5 | Storyboard | **Storyboard Director** | naskah | per scene: komposisi, sudut kamera, gerak, suasana, pencahayaan, durasi | LLM |
| 6 | Karakter | **Character Designer** | naskah + storyboard | sheet karakter (ciri visual, warna, kostum), token konsistensi, gambar referensi | LLM + Image adapter |
| 7 | Gambar | **Image Generator** | storyboard + token karakter | satu gambar per scene (aset berversi) | Image adapter |
| 8 | Animasi | **Animation Director** | gambar + prompt gerak | klip per scene (I2V/T2V atau animasi kamera) | Video adapter / FFmpeg |
| 9 | Suara | **Voice Director** | naskah + penugasan suara | berkas suara per baris (narator + dialog), durasi terukur | TTS adapter |
| 10 | Audio | **Sound Designer** | storyboard + durasi suara | SFX, ambience, musik latar per scene, mix | Synth DSP / adapter musik |
| 11 | Edit | **Video Editor** | klip + suara + SFX + musik + subtitle | video final MP4, berkas SRT/ASS | FFmpeg |
| 12 | QC | **Quality Control** | semua keluaran | laporan QC per tahap & per scene, permintaan regenerasi | aturan + STT + FFmpeg |
| 13 | Video final | — | hasil edit yang lolos QC | `assets.kind=final` | — |

**Paralelisme:** dalam tahap 7, 8, 9, 10 pekerjaan per scene berjalan paralel (dibatasi resource manager). Tahap 9 dan 10 bisa berjalan bersamaan setelah tahap 8 selesai.

**Status "Waiting for User":** dipakai ketika (a) pengguna mengaktifkan "review tiap tahap", (b) QC menemukan masalah yang butuh keputusan, (c) provider cloud terpilih tetapi API key belum ada.

---

## 7. Adapter model

Satu antarmuka internal per kategori; pipeline hanya bergantung pada antarmuka, bukan pada provider.

```python
class LLMProvider(Protocol):
    key: str; name: str
    def health(self) -> Health: ...
    def generate(self, messages: list[Message], *, schema: type[BaseModel] | None,
                 temperature: float, max_tokens: int) -> GenerationResult: ...

class TTSProvider(Protocol):
    def health(self) -> Health: ...
    def voices(self) -> list[Voice]: ...
    def synthesize(self, text: str, *, voice: str, speed: float, lang: str) -> Audio: ...

class ImageProvider(Protocol):
    def generate(self, prompt: str, *, references: list[Path], size: tuple[int,int], seed: int|None) -> ImageResult: ...

class VideoProvider(Protocol):
    def animate(self, image: Path, prompt: str, *, duration: float, fps: int, size: tuple[int,int]) -> VideoResult: ...
# STT, Music, SFX, Upscale, LipSync serupa
```

`GenerationResult` menyertakan `raw_text`, `parsed` (bila schema), `usage`, `latency_ms`, `provider`, `model`.

### 7.1 Katalog adapter

| Kategori | Adapter | Mode | Status di sandbox |
|---|---|---|---|
| LLM | `llama_cpp` (server dikelola backend) | Lokal | **Teruji** (Qwen3-0.6B) |
| LLM | `openai_compat` (Groq, OpenAI, Together, Ollama, endpoint OpenAI-compatible lain) | Cloud/Lokal | Belum teruji |
| LLM | `gemini` | Cloud (free tier) | Belum teruji |
| TTS | `supertonic` (sherpa-onnx) | Lokal | **Teruji** (id, en) |
| TTS | `piper` | Lokal | Belum teruji (butuh unduhan HF) |
| TTS | `kokoro` (sherpa-onnx) | Lokal | Belum teruji (tanpa bahasa Indonesia) |
| TTS | `elevenlabs`, `google_tts` | Cloud | Belum teruji |
| STT | `whisper` (faster-whisper) | Lokal | **Teruji** |
| STT | `groq_whisper` | Cloud | Belum teruji |
| Image | `comfyui` | Lokal | Belum teruji (butuh ComfyUI + model) |
| Image | `pollinations` | Cloud (gratis) | Belum teruji |
| Image | `hf_inference`, `fal` | Cloud | Belum teruji |
| Image | `procedural` | Lokal, **bukan AI** | **Teruji** — kartu storyboard bergaya, berlabel |
| Video | `comfyui_wan` (Wan 2.2 TI2V-5B), `comfyui_ltx` | Lokal (≥24 GB VRAM) | Belum teruji |
| Video | `fal_video` | Cloud | Belum teruji |
| Video | `kenburns` | Lokal, **bukan AI** | **Teruji** — gerak kamera dari gambar diam |
| Music | `procedural_synth` | Lokal, **bukan AI** | **Teruji** |
| Music | `comfyui_acestep` | Lokal (8 GB VRAM) | Belum teruji |
| SFX | `procedural_sfx` (DSP) | Lokal, **bukan AI** | **Teruji** |
| SFX | `comfyui_mmaudio` | Lokal | Belum teruji |
| Upscale | `lanczos` (FFmpeg) | Lokal, **bukan AI** | **Teruji** |
| Upscale | `comfyui_upscale` (SeedVR2/Real-ESRGAN) | Lokal | Belum teruji |
| Lip sync | `musetalk` / `latentsync` | Lokal (GPU) | **Belum tersedia** — di luar lingkup fase ini (bukan kategori wajib); entri katalog ditandai belum diimplementasikan |

Catatan: adapter ComfyUI untuk musik, SFX, dan upscaling memakai mekanisme template workflow yang sama dengan adapter gambar/video. Karena node untuk ACE-Step/MMAudio/SeedVR2 tidak dapat diverifikasi dari sandbox, template bawaan untuk kategori itu tidak disertakan; pengguna dapat menempelkan workflow JSON (format API ComfyUI) miliknya sendiri. Adapter ini berstatus *belum teruji*.

### 7.2 Output terstruktur dari LLM kecil

Model 0,6B tidak selalu menghasilkan JSON murni. Strategi: prompt skema ketat → ekstraksi JSON (code fence, objek pertama) → validasi Pydantic → bila gagal, kirim pesan perbaikan berisi daftar error (maks 3 percobaan) → bila tetap gagal, tahap berstatus Failed dengan pesan yang jelas. Model yang lebih besar (Qwen3-4B/8B, atau cloud) dapat dipilih di Model Library.

---

## 8. API Manager dan keamanan key

- Key disimpan di `provider_secrets` sebagai ciphertext Fernet. Master key: env `D4AI_MASTER_KEY`, atau dibuat otomatis di `data/.master_key` (mode 0600).
- API tidak pernah mengembalikan key; hanya `hint` (4 karakter terakhir) dan `configured: true/false`.
- Log dan event tidak pernah memuat key (adapter membungkus header autentikasi; ada filter redaksi di logger).
- Uji koneksi (`POST /api/providers/{key}/test`) memanggil endpoint ringan provider (mis. daftar model) dan mengembalikan status + latensi + pesan; tidak menyimpan apa pun.
- Model default per kategori disimpan di `providers.is_default`; pipeline resolusi: default kategori → adapter yang enabled.
- Batas penggunaan: nilai dokumentasi (mis. Gemini free tier, Groq 30 RPM/1.000 RPD, Cloudflare 10.000 neuron/hari) ditampilkan sebagai referensi bertanggal; bila respons provider memuat header rate-limit, angka aktual ditampilkan.

---

## 9. Workflow engine

- **DAG 13 tahap** dengan dependensi eksplisit; engine memilih tahap yang siap (semua dependensi Completed).
- **Status tugas:** `Pending`, `Running`, `Completed`, `Failed`, `Waiting for User`.
- **Antrean:** tabel `jobs`; worker asyncio memproses sesuai prioritas; satu job berat lokal pada satu waktu.
- **Resource manager:** semaphore per resource (`local-llm`, `local-audio`, `local-gpu`, `local-cpu`, `api:<provider>`) — mencegah OOM dan menghormati batas RPM.
- **Retry:** per job `max_attempts` (default 3) dengan backoff; error terakhir disimpan.
- **Resume:** `POST /api/projects/{id}/workflow/run` dengan `from_stage`; engine melewati tahap yang sudah Completed kecuali `force`.
- **Versi:** setiap kali tahap selesai, `StageVersion` baru dibuat. `POST /api/stages/{id}/restore/{version}` memulihkan versi sebelumnya (versi lama tetap ada).
- **Progres real-time:** event `job.updated`, `agent.updated`, `agent.log`, `stage.updated`, `asset.created` dikirim lewat SSE.
- **Regenerasi scene:** `POST /api/projects/{id}/scenes/{scene_id}/regenerate` membuat job hanya untuk aset scene itu, lalu menjalankan ulang tahap Edit dan QC.

---

## 10. Frontend dan UI/UX

Dark interface, sidebar kiri, workspace luas, panel kanan untuk konfigurasi. Referensi: Linear (rapi, cepat), Runway (panel aset + preview), DaVinci Resolve (timeline), ComfyUI (node graph), Blender (properties).

| Halaman | Isi |
|---|---|
| Dashboard | Proyek terakhir, status workflow, antrean job, aktivitas agent terakhir, kesehatan model |
| My Projects | Daftar proyek (grid), buat baru, duplikat, hapus, lanjutkan |
| Story Studio | Ide → Riset → Naskah (editor naskah per scene, tambah/hapus/urut scene) |
| Character Studio | Sheet karakter, token konsistensi, gambar referensi |
| Storyboard Studio | Kartu scene: komposisi, sudut kamera, gerak, suasana, durasi |
| Image Studio | Grid gambar per scene, preview, prompt, model, regenerate, upload |
| Animation Studio | Klip per scene, preview video, prompt gerak, durasi, model |
| Audio Studio | Suara (narator/dialog per baris, pilih speaker, speed, preview), SFX, musik, level |
| Video Editor | Timeline (track video/suara/SFX/musik/subtitle), preview, transisi, subtitle, render |
| AI Agents | Node workflow 13 tahap + panel detail agent (input, output, status, log) |
| Model Library | Katalog per kategori: provider, status, integrasi, hardware, biaya, dokumentasi |
| API Manager | Provider, tambah/hapus key, uji koneksi, model default, batas penggunaan |
| Settings | Mode operasi, direktori model, FFmpeg, autentikasi, penyimpanan, tentang |

---

## 11. Video editor dan rendering

- **Animasi kamera (fallback non-AI):** `zoompan` dengan parameter per scene (arah, kekuatan, kecepatan) dari Animation Director.
- **Transisi:** `xfade` (fade, dissolve, wipe) antar scene.
- **Subtitle:** dibuat dari naskah + timestamp; dibakar dengan `subtitles`/`ass`, atau disimpan sebagai SRT.
- **Audio:** voice di tempatkan sesuai urutan (`adelay`), SFX/ambience, musik dengan ducking (`sidechaincompress`), normalisasi `loudnorm`.
- **Encode:** H.264 (`libx264`, yuv420p) + AAC, 1280×720 (dapat diubah), 24 fps.
- **Pemeriksaan hasil:** `ffprobe` tidak tersedia sebagai biner terpisah → durasi, codec, dan stream dibaca dari output `ffmpeg -i` (parser kecil di `render/probe.py`).

---

## 12. Mode operasi

| Mode | Perilaku |
|---|---|
| **Local AI** | Semua tahap memakai model lokal (llama.cpp, Supertonic, Whisper) + prosedural. Tanpa API key. |
| **Free Cloud** | Semua tahap memakai adapter cloud free tier; tahap yang butuh key yang belum ada → `Waiting for User`. |
| **Hybrid** | Default per kategori: LLM cloud jika key tersedia, TTS lokal, gambar cloud, video lokal bila GPU tersedia. |

Pemilihan mode mengubah resolusi adapter default; pilihan per tahap tetap bisa diubah pengguna.

---

## 13. Tahapan implementasi dan kriteria uji

| Fase | Hasil | Kriteria uji |
|---|---|---|
| 1 | Analisis & pemilihan teknologi | Dokumen ini + hasil probe (§3) |
| 2 | Arsitektur & struktur repo | `GET /api/health` → 200; migrasi DB membuat semua tabel; `pytest` hijau |
| 3 | Backend inti | CRUD proyek, tahap, scene, versi; penyimpanan aset; autentikasi opsional; `pytest` |
| 4 | Frontend & workspace | 13 halaman ter-render, navigasi jalan, `tsc --noEmit` dan build sukses |
| 5 | Adapter & API Manager | Uji unit adapter; uji nyata llama.cpp/Supertonic/Whisper; key terenkripsi (tidak bocor di response/log) |
| 6 | Multi-agent | 10 agent dijalankan pada proyek uji dengan provider lokal; output tiap tahap valid sesuai skema |
| 7 | Integrasi image/video/audio | Aset gambar, klip, suara, SFX, musik terbentuk untuk semua scene |
| 8 | Video editor & rendering | MP4 final terbentuk dengan audio + subtitle; stream terverifikasi |
| 9 | Workflow engine & monitoring | Menjalankan seluruh alur, retry, resume, regenerate satu scene, event SSE diterima |
| 10 | Testing, dokumentasi, optimasi | Seluruh tes lulus; README instalasi; STATUS.md |

---

## 14. Risiko dan mitigasi

| Risiko | Mitigasi |
|---|---|
| RAM 3 GB di sandbox | Model dimuat lazily, satu model berat pada satu waktu, dilepas saat idle |
| LLM kecil menghasilkan JSON rusak | Validasi skema + loop perbaikan + pesan error yang jelas |
| Tidak ada GPU → I2V tidak bisa diuji | Adapter tetap ditulis; fallback Ken Burns berlabel; STATUS.md mencatat |
| API cloud tidak terjangkau dari sandbox | Adapter diuji dengan server tiruan lokal (uji unit) dan ditandai "belum teruji" di UI |
| Batas lisensi model | Katalog memuat lisensi dan catatan pembatasan; model non-komersial diberi label |
| Ukuran model besar | Model tidak pernah masuk Git; `scripts/setup_models.py` mengunduh ke `~/.d4-ai-studio` |

---

## 15. Yang sengaja tidak dilakukan sekarang

- Multi-pengguna, kolaborasi real-time, dan billing.
- Object storage dan CDN.
- Render farm terdistribusi.
- Model image/video proprietary yang butuh kartu kredit.

Semua ini bisa ditambahkan kemudian tanpa mengubah antarmuka adapter.
