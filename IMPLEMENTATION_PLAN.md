# D4-AI Studio — Rencana Implementasi

**Tanggal:** 3 Desember 2026
**Status:** Fase 1 selesai (analisis & pemilihan teknologi) → lanjut ke Fase 2
**Landasan riset:** [`RISET-ALTERNATIF-VIBLO-AI.md`](RISET-ALTERNATIF-VIBLO-AI.md)

---

## 1. Ringkasan Produk

D4-AI Studio adalah workspace produksi animasi & video berbasis AI yang berjalan lokal. Pengguna memasukkan ide/tema singkat; sistem menjalankan 10 agent secara bertahap (riset → naskah → storyboard → karakter → gambar → animasi → suara → audio → edit → QC) dan menghasilkan video akhir. Setiap tahap dapat diedit, di-regenerate per scene, dan dilanjutkan tanpa mengulang seluruh proses.

Prinsip yang dipegang:

1. **Nyata atau ditandai.** Tidak ada tombol palsu, tidak ada data dummy yang menyamarkan fitur belum jadi, tidak ada simulasi yang berpura-pura menjadi AI. Fitur yang tidak bisa dijalankan (karena hardware/API) memiliki adapter dan berstatus *belum tersedia / belum teruji*.
2. **Transparan.** Setiap aset menampilkan sumbernya: model AI tertentu, atau *prosedural (bukan AI)*. Kebutuhan GPU, API key, dan biaya ditampilkan.
3. **Lokal dulu.** Semua tahap bisa berjalan tanpa API key menggunakan model lokal; layanan cloud gratis adalah opsi.
4. **Sederhana bila cukup.** Tidak memaksakan stack yang disarankan bila alternatifnya lebih ringan.

---

## 2. Keputusan Teknologi

### 2.1 Stack utama

| Lapisan | Pilihan | Alasan |
|---|---|---|
| Backend | Python 3.11 + FastAPI + Pydantic v2 | Satu proses, mudah dijalankan lokal, cocok untuk orkestrasi AI & media |
| Database | SQLite (WAL) + SQLAlchemy 2 | Tanpa server; cukup untuk single-user; file tunggal mudah dicadangkan |
| Antrean & orkestrasi | Engine sendiri berbasis `asyncio` + tabel tugas persisten | Menggantikan Redis/Celery & LangGraph: dependensi lebih sedikit, status tugas tersimpan di DB sehingga bisa *resume*; skala yang dibutuhkan (puluhan tugas per proyek) tidak memerlukan broker terpisah |
| Frontend | React 18 + TypeScript + Vite | Build cepat, satu bahasa untuk logika UI, mudah disajikan sebagai file statis oleh backend |
| State UI | Zustand + fetch wrapper | Ringan; tanpa boilerplate |
| Graf workflow | `@xyflow/react` | Node-based workflow view |
| Ikon | `lucide-react` | Konsisten, ringan |
| Media | FFmpeg (binary dari `imageio-ffmpeg`) + PyAV | FFmpeg untuk render/mix; PyAV untuk probing. Tidak bergantung pada `apt` |
| Lokal LLM | `llama.cpp` server (OpenAI-compatible) + GGUF | CPU-friendly, satu binary, API standar |
| Lokal TTS | Kokoro-82M (ONNX) dan espeak-ng | Kokoro: kualitas neural di CPU; espeak-ng: 141 bahasa termasuk Indonesia, sangat ringan |
| Lokal image/video | ComfyUI (opsional, eksternal) | Adapter HTTP ke ComfyUI milik pengguna; tidak dipaketkan |
| Keamanan kunci API | Fernet (`cryptography`), kunci master lokal | Kunci API tidak pernah dikirim ke frontend, tidak pernah masuk log |

### 2.2 Yang tidak dipakai dan alasannya

| Tidak dipakai | Alasan |
|---|---|
| PostgreSQL, Redis, Celery | Menambah proses & dependensi tanpa manfaat pada skala single-user lokal |
| LangGraph | Engine tugas yang dibutuhkan sederhana (DAG + status + retry + resume); versi sendiri lebih mudah di-debug dan dipersistensi |
| Next.js | Backend sudah Python; SSR tidak diperlukan; Vite + static build lebih ringan |
| Docker (wajib) | Menambah beban instalasi; aplikasi harus bisa jalan dengan `venv` + `npm` |
| Model video diffusion lokal (Wan/LTX/Hunyuan) | Butuh GPU 14–80 GB; dijalankan melalui ComfyUI pengguna bila ada, adapter ditandai *butuh GPU* |

### 2.3 Batasan lingkungan pengembangan (sandbox) — terverifikasi 3 Des 2026

Sandbox: Debian 12, 2 vCPU, ±3 GB RAM, tanpa GPU. Host yang terjangkau: `pypi.org`, `files.pythonhosted.org`, `registry.npmjs.org`, `github.com`, `api.github.com`. **Tidak terjangkau:** `huggingface.co`, `hf-mirror.com`, `raw.githubusercontent.com`, `release-assets.githubusercontent.com`, `objects.githubusercontent.com`, `media.githubusercontent.com`, `image/text.pollinations.ai`, `generativelanguage.googleapis.com`, `api.groq.com`, `api.cloudflare.com`, `ollama.com`.

Konsekuensi:

- Bobot model dari Hugging Face dan aset GitHub Release **tidak bisa diunduh di sandbox**. Workaround yang terbukti: file yang tersimpan langsung di git (bukan LFS, ≤100 MB) dapat diambil lewat **Git blob API** (`api.github.com/repos/{owner}/{repo}/git/blobs/{sha}`).
- API cloud gratis **tidak bisa diuji di sandbox** → adapter ditulis, berstatus *belum teruji*.
- Model gambar/video AI **tidak bisa dijalankan di sandbox** (tanpa GPU, tanpa bobot) → adapter ditulis, berstatus *belum tersedia*.

### 2.4 Matriks verifikasi komponen

| Komponen | Sumber | Status di sandbox | Bukti |
|---|---|---|---|
| LLM lokal | `llama.cpp` build b11541 (resmi) + Qwen3-0.6B Q4_K_M GGUF | **Teruji** | Server jalan di `127.0.0.1:8081`; 172 token dalam ±7 dtk; JSON valid |
| Runtime llama.cpp | Arsip `llama-b11541-bin-ubuntu-x64.tar.gz` | **Teruji** | SHA-256 cocok dengan digest release resmi (`36ca310b…`) |
| FFmpeg | `imageio-ffmpeg` 9.0.2 | **Teruji** | libx264, aac, libass (`subtitles`/`ass`), `xfade`, `zoompan`, `loudnorm`, `sidechaincompress`, `silencedetect`, `blackdetect`, `ebur128` tersedia |
| TTS Kokoro | `model_quantized.onnx` (onnx-community/Kokoro-82M-v1.0-ONNX) + 54 suara dari repo resmi `hexgrad/kokoro` | **Teruji** | 3 suara (af_heart, am_michael, bf_emma) menghasilkan audio 24 kHz; 95 fonem tanpa simbol terbuang |
| TTS espeak-ng | `libespeak-ng.so` dari `espeakng-loader` | **Teruji** | 141 suara termasuk `id`; WAV 5,26 dtk, mean −19,8 dB |
| VAD | Silero VAD ONNX (repo resmi `snakers4/silero-vad`) | **Teruji** | Diunduh lewat Git blob API |
| PyAV | PyPI | **Teruji** | Probing durasi/sample rate |
| Image generation AI | ComfyUI / Pollinations | **Belum teruji** | Tidak ada bobot & API tidak terjangkau dari sandbox |
| Video generation AI | ComfyUI (Wan 2.2/LTX) | **Belum teruji** | Butuh GPU |
| Piper (TTS Indonesia) | `piper-tts` + suara HF | **Belum teruji** | HF terblokir; lisensi dataset `id_ID` belum jelas |
| Gemini / Groq / Cloudflare / Pollinations | API | **Belum teruji** | Host terblokir |
| STT | Endpoint OpenAI-compatible (`/audio/transcriptions`) | **Belum teruji** | Tidak ada bobot STT yang terjangkau |

> Catatan integritas: GGUF Qwen3 dan ONNX Kokoro q8 diambil dari mirror npm pihak ketiga karena HF terblokir. Hash GGUF diverifikasi terhadap `provenance.json` paket (`ac2d9771…`), dan hash arsip runtime llama.cpp diverifikasi terhadap release resmi. Hash model Kokoro q8 (`fbae9257…`) hanya cocok dengan dokumentasi paket mirror — **belum diverifikasi terhadap Hugging Face**. Kode mengutamakan sumber resmi (HF/GitHub Release) pada mesin pengguna dan menampilkan status verifikasi hash di UI.

---

## 3. Arsitektur

```
┌──────────────────────────────────────────────────────────────────────┐
│ Frontend (React + TS + Vite)                                         │
│  13 halaman · Timeline editor · Node graph · Activity monitor        │
└───────────────┬──────────────────────────────────────┬───────────────┘
                │ REST (/api/*)                        │ SSE (/api/events)
┌───────────────▼──────────────────────────────────────▼───────────────┐
│ FastAPI                                                              │
│  Routers: projects · scenes · workflow · agents · models · providers │
│           settings · media · system                                  │
├──────────────────────────────────────────────────────────────────────┤
│ Workflow Engine (asyncio)                                            │
│  DAG tugas · antrean · retry · resume · invalidasi per scene · event │
├──────────────────────────────────────────────────────────────────────┤
│ 10 Agent (input → output terstruktur, status, log)                   │
├──────────────────────────────────────────────────────────────────────┤
│ Provider Registry — satu interface internal per kategori             │
│  LLM · Image · Video · TTS · STT · Music · AudioFX · Upscale         │
├──────────────────────────────────────────────────────────────────────┤
│ Layanan: media store + versi · render FFmpeg · subtitle · QC         │
│          model manager (unduh/verifikasi) · secret store             │
├──────────────────────────────────────────────────────────────────────┤
│ SQLite (proyek, scene, artefak, tugas, log, konfigurasi provider)    │
└──────────────────────────────────────────────────────────────────────┘
        │                     │                    │
  llama.cpp server      Kokoro / espeak-ng      ComfyUI (opsional)
  (subproses terkelola)  (ONNX / lib)            HTTP
```

### 3.1 Aliran data satu proyek

```
ide ──► concept ──► script ──► storyboard ──► characters
                                            │
                    ┌───────────────────────┴───────────────┐
                    ▼ (paralel per scene)                    ▼
                  image ──► animation                    voice ──► sfx/ambience
                    └───────────────┬──────────────────────────┘
                                    ▼
                                  edit ──► QC ──► final video
```

- Tugas independen dijalankan paralel (gambar per scene, suara per scene, musik + SFX).
- Setiap tugas menyimpan output ke tabel `artifacts` dengan nomor versi.
- Mengubah satu scene hanya meng-invalidasi tugas hilir milik scene itu (gambar, animasi, suara, audio, edit, QC, final) — bukan seluruh proyek.

### 3.2 Struktur repository

```
love-letter/
├── IMPLEMENTATION_PLAN.md
├── RISET-ALTERNATIF-VIBLO-AI.md
├── README.md
├── backend/
│   ├── requirements.txt
│   ├── app/
│   │   ├── main.py                 # app FastAPI, static frontend, lifespan
│   │   ├── config.py               # D4AI_HOME, path, pengaturan
│   │   ├── db.py                   # engine SQLite, sesi
│   │   ├── orm.py                  # model SQLAlchemy
│   │   ├── schemas.py              # skema Pydantic (API + output LLM)
│   │   ├── security.py             # secret store (Fernet), masking
│   │   ├── events.py               # bus event SSE
│   │   ├── api/                    # router per domain
│   │   ├── providers/              # adapter model (satu interface per kategori)
│   │   ├── agents/                 # 10 agent
│   │   ├── engine/                 # workflow engine, definisi tahap
│   │   └── services/               # media, render, subtitle, QC, model manager, json_llm
│   └── tests/                      # unit + integration
├── frontend/
│   ├── package.json, vite.config.ts, tsconfig.json, index.html
│   └── src/
│       ├── pages/                  # 13 halaman
│       ├── components/             # sidebar, timeline, node graph, monitor, preview
│       ├── lib/                    # api client, store, hooks
│       └── styles/
├── scripts/                        # setup.sh, dev.sh, test.sh
└── .gitignore
```

Data runtime (DB, media, model) berada di `D4AI_HOME` (default `~/.d4-ai-studio`), **di luar Git**.

---

## 4. Model Data

| Tabel | Isi utama |
|---|---|
| `projects` | nama, ide, genre, bahasa, rasio, durasi target, mode, pengaturan |
| `scenes` | urutan, judul, narasi, dialog, deskripsi visual, kamera, suasana, durasi, transisi |
| `characters` | nama, peran, deskripsi, ciri visual, artefak referensi, suara |
| `artifacts` | jenis, versi, path, metadata, sumber (model/prosedural), prompt, parameter, pembuat |
| `jobs` | satu eksekusi workflow per proyek |
| `tasks` | kunci tugas, tahap, agent, scene, status, dependensi, percobaan, input, output, error |
| `agent_logs` | agent, level, pesan, data |
| `provider_configs` | provider, base URL, model default, kunci terenkripsi, status uji, catatan batas pakai |
| `app_settings` | pengaturan global (mode, resolusi, fps, model default per kategori) |

**Status tugas:** `Pending`, `Running`, `Completed`, `Failed`, `Waiting for User`.

**Versi artefak:** setiap regenerasi menambah versi baru dan menjadikannya *current*; versi lama tetap dapat dipulihkan.

---

## 5. Agent

Setiap agent adalah kelas dengan `name`, `role`, `input schema`, `output schema`, `run()`, pencatatan log, dan status. Agent memanggil provider lewat registry; tidak ada agent yang langsung bergantung pada model tertentu.

| # | Agent | Input | Output |
|---|---|---|---|
| 1 | Story Researcher | ide, genre, bahasa | konsep: logline, genre, tone, audiens, tema, daya tarik, saran judul |
| 2 | Script Writer | konsep, jumlah scene, durasi | judul, sinopsis, scene (narasi, dialog, setting, beat) |
| 3 | Storyboard Director | script per scene | shot, sudut & gerak kamera, komposisi, aksi karakter, mood, pencahayaan, palet, prompt gambar, prompt video, durasi |
| 4 | Character Designer | script | karakter (peran, deskripsi, ciri visual, palet, prompt referensi, saran suara) + gambar referensi |
| 5 | Image Generator | storyboard scene, referensi karakter | gambar scene |
| 6 | Animation Director | gambar, prompt video, durasi | klip video scene |
| 7 | Voice Director | narasi & dialog, karakter | audio narasi/dialog per scene + penugasan suara |
| 8 | Sound Designer | mood scene, aksi | SFX, ambience, musik latar |
| 9 | Video Editor | klip, audio, subtitle, transisi | video final + berkas subtitle |
| 10 | Quality Control | seluruh artefak | laporan QC: daftar masalah, tingkat keparahan, permintaan regenerasi per scene |

**Keandalan output LLM:** prompt meminta JSON kecil per panggilan (per scene, bukan satu dokumen besar); hasil di-parse (termasuk ekstraksi dari code fence), divalidasi Pydantic, dan diperbaiki hingga 2 kali dengan umpan balik error. Jika tetap gagal → tugas `Failed` dengan pesan jelas (tidak ada data palsu).

---

## 6. Provider & Model Manager

### 6.1 Interface internal

```python
class LLMProvider(Protocol):
    def chat_json(self, system: str, user: str, schema: type[BaseModel], **kw) -> BaseModel: ...
class ImageProvider(Protocol):
    def generate(self, prompt: str, *, reference_images: list[Path], size: tuple[int,int], **kw) -> ImageResult: ...
class VideoProvider(Protocol):
    def animate(self, image: Path, prompt: str, duration: float, **kw) -> VideoResult: ...
class TTSProvider(Protocol):
    def voices(self) -> list[Voice]; def synthesize(self, text: str, voice: str, out: Path, **kw) -> AudioResult: ...
class AudioProvider(Protocol):
    def generate(self, kind: Literal["sfx","ambience","music"], description: str, duration: float, out: Path) -> AudioResult: ...
```

Mengganti model = mengganti entri default di registry; pipeline tidak berubah.

### 6.2 Katalog model

| Kategori | Entri | Metode integrasi | Kebutuhan | Biaya | Status |
|---|---|---|---|---|---|
| LLM | Qwen3-0.6B Q4_K_M | llama.cpp server terkelola | CPU, ±1 GB RAM | Rp0 | Teruji |
| LLM | OpenAI-compatible (Ollama, LM Studio, vLLM) | HTTP | Tergantung model | Rp0 | Belum teruji |
| LLM | Groq | HTTP OpenAI-compatible | API key | Free tier (30 RPM/1.000 RPD per 3 Des 2026) | Belum teruji |
| LLM | Gemini | HTTP OpenAI-compatible | API key | Free tier tanpa kartu (per 3 Des 2026) | Belum teruji |
| LLM | Cloudflare Workers AI | HTTP OpenAI-compatible | API key + account ID | 10.000 neuron/hari (per 3 Des 2026) | Belum teruji |
| LLM | Pollinations Text | HTTP OpenAI-compatible | Tanpa key | Gratis (per 3 Des 2026) | Belum teruji |
| Image Generation | ComfyUI | HTTP (workflow JSON) | GPU sesuai model | Rp0 | Belum teruji |
| Image Generation | Pollinations Image | HTTP | Tanpa key | 45 dtk/gambar (per 3 Des 2026) | Belum teruji |
| Image Generation | Kartu Prosedural | Render PIL | CPU | Rp0 | Teruji — **bukan AI** |
| Video Generation | ComfyUI I2V/T2V (Wan 2.2/LTX) | HTTP (workflow JSON) | GPU 14–32 GB | Rp0 | Belum teruji |
| Video Generation | Gerak Prosedural | FFmpeg (zoom/pan) | CPU | Rp0 | Teruji — **bukan AI** |
| TTS | Kokoro-82M q8 | ONNX Runtime | CPU, ±250 MB | Rp0 | Teruji (Inggris) |
| TTS | espeak-ng | libespeak-ng | CPU | Rp0 | Teruji (141 bahasa, robotic) |
| TTS | Piper | `piper-tts` + suara HF | CPU | Rp0 | Belum teruji |
| TTS | OpenAI-compatible TTS | HTTP `/audio/speech` | Endpoint | Bervariasi | Belum teruji |
| STT | OpenAI-compatible STT | HTTP `/audio/transcriptions` | Endpoint | Bervariasi | Belum teruji |
| Music Generation | ComfyUI Audio | HTTP (workflow JSON) | GPU | Rp0 | Belum teruji |
| Music Generation | Synth Prosedural | numpy | CPU | Rp0 | Teruji — **bukan AI** |
| Audio Effects | Synth SFX Prosedural | numpy | CPU | Rp0 | Teruji — **bukan AI** |
| Upscaling | ComfyUI Upscale | HTTP (workflow JSON) | GPU | Rp0 | Belum teruji |
| Upscaling | FFmpeg Lanczos | FFmpeg | CPU | Rp0 | Teruji — **bukan AI** |

Setiap entri menampilkan: nama, provider, kategori, status ketersediaan, metode integrasi, kebutuhan hardware, biaya, status API, dokumentasi, lisensi, dan tanggal pengecekan.

### 6.3 Aturan kejujuran

- Hasil provider prosedural selalu diberi label **"Prosedural — bukan AI"** pada artefak dan di UI.
- Jika model AI untuk sebuah tahap tidak tersedia, tugas berhenti dengan status `Waiting for User` dan pesan yang menyebutkan penyebab serta pilihan (konfigurasi model, atau lanjut dengan fallback prosedural). Sistem tidak diam-diam mengganti AI dengan prosedural.
- Adapter yang belum diuji menampilkan lencana **"Belum teruji"**.

---

## 7. Workflow Engine

- **Tahap (13):** buat proyek → ide → riset → naskah → storyboard → karakter → gambar → animasi → suara → audio → edit → QC → video final.
- **Antrean:** satu worker `asyncio` memproses tugas sesuai dependensi; tugas independen berjalan paralel dengan batas konkurensi per kategori (LLM 1, media 2).
- **Retry:** tugas gagal dicoba ulang otomatis (maks 2) dengan backoff; setelah itu `Failed` dan workflow berhenti di titik itu (tugas lain yang tidak bergantung tetap berjalan).
- **Resume:** semua status tersimpan di DB; memulai ulang melanjutkan dari tugas terakhir yang belum selesai.
- **Invalidasi:** mengedit scene/artefak menandai tugas hilir scene tersebut sebagai `Pending` dan menghapus status current artefak terkait; versi lama tetap ada.
- **Waiting for User:** digunakan saat (a) model yang dibutuhkan tidak tersedia, (b) QC meminta keputusan regenerasi.
- **Progres real-time:** SSE `/api/events` (task/job/log/artifact) + polling sebagai cadangan.
- **Resource:** menampilkan penggunaan CPU/RAM/disk dan status proses llama.cpp; tidak ada klaim pengelolaan GPU selain menampilkan kebutuhan.

---

## 8. Frontend

Dark interface, sidebar kiri, workspace luas, panel konfigurasi kanan, activity monitor, progress indicator. Referensi desain: Linear (tipografi & kepadatan), Runway (panel media), DaVinci Resolve (timeline), Blender/ComfyUI (node graph), Notion (editor teks). Tidak memakai template dashboard generik.

| # | Halaman | Fungsi |
|---|---|---|
| 1 | Dashboard | status sistem (LLM, FFmpeg, TTS, model gambar), proyek terbaru, aktivitas, sumber daya |
| 2 | My Projects | buat/buka/duplikat/hapus, lanjutkan proyek belum selesai |
| 3 | Story Studio | ide → konsep → naskah; edit narasi/dialog; versi; regenerate |
| 4 | Character Studio | daftar karakter, ciri visual, gambar referensi, suara |
| 5 | Storyboard Studio | kartu storyboard per scene, urutan scene, durasi |
| 6 | Image Studio | gambar per scene, pilih model, ubah prompt, regenerate, versi, preview |
| 7 | Animation Studio | klip per scene, pengaturan gerak/durasi, preview video |
| 8 | Audio Studio | narasi/dialog, pilih suara, SFX/ambience/musik, level audio |
| 9 | Video Editor | timeline multi-track, transisi, subtitle, render, preview hasil |
| 10 | AI Agents | 10 agent: status, input, output, log; node graph workflow |
| 11 | Model Library | katalog, filter kategori, status, unduh/verifikasi model lokal, set default |
| 12 | API Manager | provider, tambah/hapus key, uji koneksi, status, model default, batas pakai |
| 13 | Settings | mode (Free Cloud/Local/Hybrid), resolusi, fps, bahasa, penyimpanan, kunci master |

---

## 9. Tahapan Implementasi (10 fase)

Setiap fase memiliki kriteria uji yang harus lulus sebelum lanjut.

| Fase | Lingkup | Kriteria uji |
|---|---|---|
| 1 | Analisis riset & pilih teknologi | Dokumen ini; matriks verifikasi (§2.4) terisi dengan bukti nyata |
| 2 | Arsitektur & struktur repository | Struktur direktori terbentuk; `scripts/setup.sh` dan `scripts/dev.sh` berjalan; `.gitignore` benar |
| 3 | Backend, database, autentikasi lokal bila perlu | `pytest` untuk DB, secret store (enkripsi/masking), event bus; migrasi tabel; endpoint health |
| 4 | Frontend & workspace | 13 halaman ter-render, navigasi berfungsi, terhubung ke API nyata; `tsc --noEmit` + `vite build` lulus |
| 5 | Adapter model & API Manager | Uji unit tiap adapter dengan mock transport; uji nyata: LLM lokal, Kokoro, espeak; uji koneksi provider (HTTP nyata) |
| 6 | Multi-agent | 10 agent menghasilkan output terstruktur tervalidasi pada proyek uji; log & status tercatat |
| 7 | Integrasi image, video, audio | Rantai gambar → animasi → suara → audio berjalan pada proyek uji; label sumber benar |
| 8 | Video editor & rendering | Render video final MP4 (H.264/AAC) dengan subtitle, transisi, mix audio; probing lulus |
| 9 | Workflow engine & monitoring | Resume setelah interrupt; retry; invalidasi per scene; progres SSE tampil di UI |
| 10 | Testing, debugging, dokumentasi, optimasi | Integration test pipeline penuh; docs instalasi/konfigurasi; `README` cara jalan |

---

## 10. Rencana Verifikasi End-to-End

Proyek uji di sandbox: ide "kucing kecil yang tersesat di kota hujan", 3 scene, bahasa Indonesia.

1. LLM lokal menghasilkan konsep, naskah, storyboard, karakter (JSON tervalidasi).
2. Gambar: model AI tidak tersedia → tugas `Waiting for User` → pengguna memilih **Kartu Prosedural** secara eksplisit.
3. Animasi: **Gerak Prosedural** (FFmpeg).
4. Suara: espeak-ng `id` (atau Kokoro untuk bahasa Inggris).
5. Audio: synth prosedural (ambience hujan, musik).
6. Edit: render MP4 + SRT; QC memeriksa dan melaporkan.
7. Uji regenerate: ubah satu scene → hanya tugas scene itu yang diulang.
8. Uji resume: hentikan proses di tengah → jalankan lagi → lanjut dari tahap terakhir.

---

## 11. Risiko & Mitigasi

| Risiko | Mitigasi |
|---|---|
| Model LLM kecil (0,6 B) menghasilkan JSON tidak valid | Prompt per unit kecil, validasi skema, loop perbaikan, pesan error jelas |
| Kualitas narasi model kecil terbatas | Adapter cloud atau model lokal yang lebih besar dapat diganti tanpa mengubah pipeline |
| Bobot model dari mirror pihak ketiga | Verifikasi hash; sumber resmi diutamakan; status verifikasi ditampilkan |
| ComfyUI/Cloud API belum teruji | Adapter ditandai *belum teruji*; kontrak HTTP mengikuti dokumentasi resmi; uji koneksi nyata tersedia di UI |
| Render FFmpeg di CPU lambat | Render per scene, konkurensi terbatas, progres real-time |
| Tidak ada GPU | Model video AI tidak dijalankan; fallback prosedural berlabel |

---

## 12. Lisensi & Kepatuhan

- Kokoro-82M: Apache-2.0. Qwen3-0.6B: Apache-2.0. llama.cpp: MIT. Silero VAD: MIT. espeak-ng: GPL-3.0 (digunakan sebagai pustaka dinamis, tidak didistribusikan dalam repo).
- Model/alat dengan lisensi non-komersial atau batas wilayah dari riset **tidak dimasukkan** sebagai default (FLUX.2 dev, F5-TTS, OmniVoice, MMS-TTS, Wav2Lip, MusicGen/AudioGen, HunyuanVideo 1.5, MiniMax H3).
- Voice cloning tidak disediakan pada Fase 1–10; katalog hanya memuat TTS dengan suara bawaan. Jika ditambahkan kemudian, wajib persetujuan pemilik suara.
- Batas pakai layanan gratis dicantumkan dengan tanggal pengecekan dan tautan sumber; tidak ada klaim "gratis" untuk layanan berbayar.

---

## 13. Cara Menjalankan (target)

```bash
# 1. Persiapan
./scripts/setup.sh            # venv backend, dependensi frontend, (opsional) unduh model

# 2. Pengembangan
./scripts/dev.sh              # backend :8000, frontend :5173 (proxy /api)

# 3. Produksi lokal
cd frontend && npm run build  # hasil build disajikan backend di :8000

# 4. Uji
./scripts/test.sh             # pytest backend + typecheck/build frontend
```

Variabel lingkungan utama: `D4AI_HOME` (default `~/.d4-ai-studio`), `D4AI_MASTER_KEY` (opsional; bila kosong dibuat kunci lokal acak), `D4AI_LLM_BASE_URL` (opsional; override endpoint LLM).
