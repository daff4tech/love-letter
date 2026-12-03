# Status

Terakhir diperbarui: 2026-12-03.

## Fase

| Fase | Isi | Status |
|------|-----|--------|
| 1 | Inti: config, DB, event bus, storage, keamanan, FFmpeg | selesai |
| 2 | Adapter model + registry + katalog | selesai |
| 3 | Render: Ken Burns, transisi, subtitle, mixer, compose | selesai |
| 4 | Frontend React: 13 halaman | selesai |
| 5 | Workflow engine, worker, 10 agent | selesai |
| 6 | API, SSE, autentikasi opsional | selesai |
| 7 | Tes backend, uji E2E dengan model lokal | selesai |
| 8 | Skrip, dokumentasi, README | selesai |
| 9 | ComfyUI gambar/video, musik/SFX/upscale berbasis model | belum |
| 10 | Lip sync | di luar lingkup |

## Verifikasi

| Pemeriksaan | Hasil |
|-------------|-------|
| `pytest -q` (backend) | 38 lulus |
| `ruff check app tests --select F,E9` | bersih |
| `tsc --noEmit` (frontend) | bersih |
| `vite build` (frontend) | sukses, ±620 kB JS (196 kB gzip) |
| `vitest run` (frontend, komponen) | 10 lulus |
| `vitest run` (uji kontrak ke backend sungguhan) | 10 lulus |
| E2E nyata via TestClient | job `Completed` 127 dtk, 11 agent run, QC 100, final 23,17 dtk |
| E2E lewat HTTP + SPA | halaman, aset, `/media`, `/api/*` mengembalikan 200 |

E2E nyata memakai qwen3-0.6b + Supertonic + Whisper + adapter prosedural pada 640×360@24, 2 scene.

Uji kontrak (`frontend/src/test/contract.test.ts`) memanggil setiap fungsi `src/api.ts` terhadap
backend sungguhan; dengan `D4AI_CONTRACT_WORKFLOW=1` ia juga menjalankan workflow penuh sampai
video final (128 dtk, 11 agent run `Completed`).

## Perbaikan yang ditemukan uji kontrak

1. `TTSProvider` tidak punya `_now_ms`, sehingga pemeriksaan kesehatan ElevenLabs dan Google TTS
   melempar exception.
2. Membatalkan workflow saat job menunggu review meninggalkan job di status `Waiting for User`.
3. Pembatalan yang masuk saat tahap berjalan dikalahkan jeda review: workflow yang sudah dibatalkan
   hidup lagi sebagai `waiting_user`.
4. Fallback SPA menjawab `index.html` untuk path API/media dan berkas yang tidak dikenal
   (mis. `/d4ai.db`); sekarang 404.

## Yang sudah berjalan

- 13 tahap, 10 agent + Finalizer, review per tahap, lanjut/batal, perbaikan otomatis setelah QC.
- Regenerasi per scene untuk gambar, animasi, suara, audio.
- Versi tahap dan pemulihan versi.
- Mode local / free_cloud / hybrid, default model per kategori, uji koneksi model dan provider.
- Kunci API provider terenkripsi; autentikasi satu akun opsional.
- Render 1280×720 24 fps H.264/AAC dengan transisi, subtitle, dan ducking musik.

## Batasan yang diketahui

- Adapter cloud **belum diuji terhadap layanan sungguhan** (jaringan lingkungan uji memblokir
  provider cloud). Lihat `docs/MODEL_SOURCES.md`.
- Tanpa GPU dan tanpa ComfyUI, tahap gambar dan animasi menghasilkan kartu prosedural dan Ken Burns
  yang berlabel **bukan AI**.
- Musik dan SFX prosedural (NumPy), bukan model generatif.
- `ffprobe` tidak tersedia; probing memakai parser `ffmpeg -i` di `render/ffmpeg.py`.
- Silero VAD tidak dipakai (gagal memuat model); Whisper berjalan tanpa VAD.
- Paket Python yang dipakai: React 19 (rencana menyebut React 18), Vite 8, TypeScript 7.
