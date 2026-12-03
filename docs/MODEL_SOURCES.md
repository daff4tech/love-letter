# Sumber model

Semua model lokal diuji pada lingkungan uji (Debian 12, 2 vCPU, ±3 GB RAM, tanpa GPU, 2026-12-03).
Kolom **Teruji** berarti adapter benar-benar dijalankan pada lingkungan itu.

## Lokal — teruji

| Kategori | Model | Adapter | Lisensi | Ukuran | Teruji |
|----------|-------|---------|---------|--------|--------|
| LLM | Qwen3-0.6B Q4_K_M (GGUF) | `llama_cpp` | Apache-2.0 | 397 MB | ya |
| TTS | Supertonic 3 (sherpa-onnx, 10 speaker, 44,1 kHz) | `supertonic` | MIT | 145 MB | ya |
| STT | Whisper small CT2 int8 | `whisper` | MIT | 248 MB | ya |
| Gambar | Kartu prosedural (Pillow) | `procedural` | — | — | ya (**bukan AI**) |
| Video | Ken Burns (`zoompan`) | `kenburns` | — | — | ya (**bukan AI**) |
| Musik | Synth prosedural (NumPy) | `procedural_synth` | — | — | ya (**bukan AI**) |
| SFX | DSP prosedural (NumPy) | `procedural_sfx` | — | — | ya (**bukan AI**) |
| Upscale | Lanczos (Pillow) | `lanczos` | — | — | ya (**bukan AI**) |

Runtime LLM: `llama.cpp` build `b11541` (`llama-server`). Server dijalankan dengan
`--alias local`; thinking Qwen3 dimatikan lewat `chat_template_kwargs.enable_thinking=false`.

## Lokal — belum terpasang / belum teruji

| Kategori | Model | Adapter | Catatan |
|----------|-------|---------|---------|
| Gambar | Z-Image Turbo, FLUX.2 klein 4B, Qwen-Image-2512 | `comfyui` | perlu ComfyUI + GPU; bobot tidak diunduh |
| Video | Wan 2.2 TI2V-5B (Apache-2.0, ±24 GB) | `comfyui` | di luar kapasitas lingkungan uji |
| Video | HunyuanVideo 1.5 (±14 GB), LTX-2.5 (±32 GB) | `comfyui` | non-komersial / terlalu besar |
| Lip sync | MuseTalk, LatentSync | — | `NotAvailable` (di luar lingkup) |

Adapter ComfyUI membaca template workflow dari `D4AI_COMFYUI_URL`; template musik, SFX, dan upscale
tidak disertakan.

## Cloud free tier — belum teruji

Jaringan lingkungan uji memblokir endpoint provider cloud, jadi adapter berikut **hanya teruji
secara unit** (bentuk permintaan/respons), bukan terhadap layanan sungguhan.

| Provider | Kategori | Batas free tier (per riset) |
|----------|----------|-----------------------------|
| Gemini | LLM | free tier; kuota per model |
| Groq | LLM | 30 RPM, 1.000 RPD |
| Cloudflare Workers AI | LLM, gambar | 10.000 neuron/hari |
| fal.ai Sandbox | gambar, video | 15 permintaan/hari |
| Pollinations | gambar | ±45 detik/gambar |
| Google TTS | TTS | 1 juta karakter/bulan |

Angka di atas dari riset (`RISET-ALTERNATIF-VIBLO-AI.md`), bukan dari pengukuran langsung.

## Hindari untuk pemakaian komersial

FLUX.2 dev / klein 9B, F5-TTS, OmniVoice, MMS-TTS `ind`, Wav2Lip, MusicGen / AudioGen / MMAudio,
HunyuanVideo 1.5, LTX-2.5, WanGP, n8n, Remotion, OpenMontage (AGPLv3 untuk SaaS).

## Letak berkas

```
$D4AI_DATA_DIR/
  d4ai.db                     SQLite
  .master_key                 kunci Fernet
  logs/llama-server.log
  models/*.gguf
  models/supertonic-3/        7 berkas
  models/whisper-small-ct2/   4 berkas
  llama.cpp/llama-b11541/     llama-server + lib
  projects/<project_id>/<kind>/
```
