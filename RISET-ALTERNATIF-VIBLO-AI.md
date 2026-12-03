# Riset Mendalam: Alternatif Viblo AI yang Gratis / Open-Source

**Tanggal pemeriksaan semua informasi:** 3 Desember 2026
**Kurs acuan:** Rp18.403 per USD (JISDOR Bank Indonesia, 2 Des 2026) — [2](https://www.bi.go.id/id/statistik/informasi-kurs/jisdor/default.aspx)
**Metode:** pencarian web berlapis + verifikasi langsung ke sumber primer (GitHub REST API untuk stars/lisensi/tanggal push terakhir, isi README dan file LICENSE, dokumentasi resmi Hugging Face/Google/Cloudflare/Groq).

> **Cara membaca laporan ini**
> - Angka stars, lisensi repo, dan tanggal push terakhir diambil dari GitHub API pada 3 Des 2026.
> - **Lisensi kode dan lisensi bobot model sering berbeda.** Keduanya dicantumkan terpisah. Yang menentukan boleh/tidaknya dipakai secara komersial adalah **lisensi bobot**.
> - Klaim hardware/kuota yang hanya ditemukan di blog pihak ketiga ditandai **[belum terverifikasi]**.
> - "Gratis" berarti tanpa biaya lisensi. Biaya listrik, GPU, dan waktu tetap ada.

---

## 1. Executive Summary

### 1.1 Apa yang ditawarkan Viblo AI (verifikasi 3 Des 2026)

Viblo AI (viblo.ai) adalah editor video pendek berbasis browser untuk TikTok/Reels/Shorts: auto-clipping, voiceover AI (35+ suara ElevenLabs), auto-caption, script generator, AI video generator, AI image generator, layout split-screen, dan timeline editor.

| Paket | Bulanan | Tahunan | Video pendek | Kredit |
|---|---|---|---|---|
| Starter | $25 | $150/thn | 30/bln | 200 |
| Creator | $49 | $294/thn | 90/bln | 500 |
| Business | $99 | $594/thn | 200/bln | 1.200 |

Sumber: halaman harga resmi [1](https://viblo.ai/pricing/) dan [3](https://app.viblo.ai/price-page); ulasan independen [2](https://techpilot.ai/tools/viblo/), [5](https://toolso.ai/tool/viblo).

**Tidak ada free tier permanen.** Uji coba 7 hari otomatis berubah menjadi langganan kecuali dibatalkan, dan kebijakan refund menyatakan kartu yang dimasukkan authorizing penagihan otomatis [4](https://taletok.io/blog/viblo-ai-alternatives/). Paket termurah sekitar Rp15.400 per video pendek (Starter bulanan, 30 video) — [2](https://techpilot.ai/tools/viblo/).

### 1.2 Kesimpulan utama

1. **Tidak ada satu platform gratis yang setara Viblo secara fitur penuh.** Namun ada tiga kerangka open-source yang bisa menjadi fondasi pengganti: **OpenMontage** (orkestrasi produksi video, AGPLv3), **HyperFrames** (komposisi HTML→video, Apache-2.0), dan **ComfyUI** (engine inference + API, GPL-3.0).
2. **Semua 20 kemampuan yang diminta bisa ditutup** oleh model open-source yang bobotnya dapat diunduh. Yang paling berat secara hardware: text-to-video dan image-to-video (GPU 24 GB ke atas untuk kualitas 720p), lip sync resolusi tinggi (18 GB), dan upscaling video.
3. **Biaya Rp0 memang mungkin** dengan tiga jalur: (a) hardware sendiri — biaya hanya listrik; (b) GPU gratis Kaggle (30 jam/minggu T4×2); (c) API gratis tanpa kartu kredit (Gemini, Groq, Cloudflare Workers AI, Pollinations).
4. **Jebakan lisensi terbesar** yang harus dihindari jika produk akan dikomersialkan:

| Jangan dipakai untuk komersial | Alasan |
|---|---|
| FLUX.2 [dev], FLUX.2 klein 9B, FLUX.1 Kontext [dev] | FLUX Non-Commercial License; self-host komersial wajib lisensi berbayar BFL |
| F5-TTS (bobot resmi), OmniVoice, MMS-TTS | Bobot CC-BY-NC |
| Wav2Lip | Non-komersial (dilatih di LRS2) |
| MusicGen, AudioGen, MMAudio, AudioLDM, TangoFlux | Bobot CC-BY-NC |
| HunyuanVideo 1.5 | Lisensi Tencent mengecualikan Uni Eropa, Inggris, Korea Selatan |
| MiniMax H3 | Lisensi mengecualikan UE, Inggris, Korea Selatan, **dan Amerika Serikat**; >$20 jt/thn perlu izin tertulis; wajib atribusi |
| LTX-2.5 | Gratis hanya untuk entitas dengan pendapatan <$10 juta/tahun |
| WanGP | Dilarang menjualnya sebagai SaaS/API berbayar tanpa lisensi terpisah |
| n8n | Sustainable Use License (bukan open source OSI) |
| Remotion | Lisensi berbayar untuk perusahaan >3 karyawan |

5. **Rekomendasi:** Opsi A (Zero Budget) = OpenMontage + ComfyUI + model lokal + Gemini/Groq gratis. Opsi B (Hybrid) = GPU 24 GB + Wan 2.2/LTX-2.5 lokal + API gratis untuk teks. Opsi C (Best Quality) = model lokal untuk bulk + API berbayar hanya untuk "hero shot".

### 1.3 Klasifikasi hasil

| Kelas | Isi |
|---|---|
| **1. 100% gratis & open source** | ComfyUI, HyperFrames (framework), OpenCut, Concat, MoviePy, FFmpeg, faster-whisper, WhisperX, Kokoro, Piper, Supertonic 3, MuseTalk, SeedVR2, RIFE, ACE-Step, Wan 2.2, Z-Image, FLUX.2 klein 4B, Qwen-Image-Edit, Kandinsky 6.0 Video, LongCat-Video, VACE, Wan-Animate-2 |
| **2. Gratis dengan model lokal** | Semua model di atas yang butuh GPU; WanGP; LTX-2.5 (batas $10 jt); HunyuanVideo 1.5 (batas wilayah); MiniMax H3 (batas wilayah + $20 jt); Stable Audio Open (batas $1 jt) |
| **3. Platform dengan free tier** | Google Flow, Dreamina, Kling, Hailuo, PixVerse, HeyGen, Synthesia, ElevenLabs, Google Vids, HyperFrames Studio, OpenShorts Cloud, Open Generative AI (hosted) |
| **4. API dengan free quota** | Gemini API, Groq, Cloudflare Workers AI, Hugging Face ZeroGPU, Pollinations Classic, Pexels/Pixabay/Unsplash, Google Cloud TTS, fal.ai Sandbox |
| **5. Gratis bersyarat / community hosted** | Hugging Face Spaces (pakai Space milik orang lain), Open Generative AI (UI gratis, model cloud via MuAPI berbayar), MoneyPrinterTurbo (gratis jika pakai Ollama + Edge TTS + Pexels), VoiceStudio (app gratis, bobot default non-komersial) |
| **6. Eksperimental yang potensial** | OpenCut-AI, MakeMyClip/editor, MAGI-2-preview (8 GPU Hopper), Agnes-Video-2.0-MoE, LingBot-Video, ComfyUI-PuLID-Flux2, FramePack, Qwen3-ASR, MOSS-TTSD |

---

## 2. Daftar Platform Alternatif Viblo AI

### 2.1 Platform open-source "all-in-one" (kandidat utama)

| Aspek | **OpenMontage** | **HyperFrames (HeyGen)** | **ComfyUI** |
|---|---|---|---|
| Fungsi | Sistem produksi video agentik: riset, skrip, storyboard, aset, edit, komposisi akhir | Framework HTML/CSS/JS → MP4 deterministik + editor untuk agent | Engine inference node-based untuk gambar, video, audio, 3D |
| Kategori | Orkestrasi video end-to-end | Komposisi & editing video | Orkestrasi model AI |
| Gratis? | Kode gratis; API berbayar opsional | Framework, CLI, render lokal gratis; Studio app punya free plan (20.000 kredit awal), Pro $25/bln | Ya |
| Open Source? | Ya | Framework ya; Studio app tidak | Ya |
| API | Tidak ada API publik; dikendalikan lewat AI coding agent (Claude Code, Cursor, Codex) | CLI (`npx hyperframes`), skills untuk agent, cloud render berbayar | REST + WebSocket di port 8188: `/prompt`, `/history`, `/view`, `/upload/image`, `/queue` [3](https://www.sygnal.com/kb/exposing-comfyui-as-an-external-api) |
| Self-hosting | Ya | Ya (render lokal, atau AWS Lambda/Cloud Run sendiri) | Ya |
| Hardware | CPU-only untuk jalur tanpa API key; GPU untuk video lokal | CPU (Node.js 22.19+, FFmpeg) | CPU/GPU, 8–24 GB+ tergantung model |
| Kualitas | Demo di README (trailer sinematik, animasi 60 dtk); contoh biaya $1,33 untuk 60 dtk | Render lokal tanpa watermark sampai 4K; ~450 blok katalog | Standar de facto; mendukung hampir semua model terbuka |
| Aktivitas | Push terakhir 1 Des 2026; 85.249 stars; 376 issue terbuka | Push 3 Des 2026; 95.112 stars | Push 3 Des 2026; 149.762 stars |
| Lisensi | **AGPLv3** (copyleft: modifikasi yang disajikan lewat jaringan wajib dibuka) | **Apache-2.0** (framework); tidak ada biaya per render | **GPL-3.0** |
| GitHub | [OpenMontageInc/OpenMontage](https://github.com/OpenMontageInc/OpenMontage) | [heygen-com/hyperframes](https://github.com/heygen-com/hyperframes) | [Comfy-Org/ComfyUI](https://github.com/Comfy-Org/ComfyUI) |
| Website | [openmontage.video](https://openmontage.video) | [hyperframes.heygen.com](https://hyperframes.heygen.com) | [comfy.org](https://www.comfy.org) |
| Dokumentasi | `docs/PROVIDERS.md`, `docs/ARCHITECTURE.md`, `AGENT_GUIDE.md` | [hyperframes.heygen.com/introduction](https://hyperframes.heygen.com/introduction) | [docs.comfy.org](https://docs.comfy.org) |

**Yang membuat OpenMontage paling relevan:** jalur "nol API key" — Piper TTS (offline), footage dari Archive.org/NASA/Wikimedia Commons/Pexels/Pixabay, komposisi Remotion atau HyperFrames, pascaproduksi FFmpeg. Dengan GPU, aktifkan `VIDEO_GEN_LOCAL_ENABLED=true` untuk Wan 2.1/2.2, Hunyuan, CogVideo, atau LTX. Storyboard menjadi gerbang persetujuan sebelum render. Mendukung 60+ provider. Dukungan LLM lokal (Ollama/LM Studio) **masih "coming soon"** — saat ini wajib memakai AI coding agent.

**Catatan lisensi OpenMontage:** AGPLv3. Untuk produk SaaS, Anda wajib membuka kode modifikasi Anda. Untuk penggunaan internal atau sebagai alat produksi, tidak masalah. HyperFrames (Apache-2.0) adalah pilihan yang lebih aman secara lisensi untuk komponen komposisi.

| Aspek | **WanGP (dulu Wan2GP)** | **Open Generative AI** | **OpenShorts** |
|---|---|---|---|
| Fungsi | App web low-VRAM untuk Wan, HunyuanVideo 1.5, LTX-2.x, MiniMax H3, LongCat, Kandinsky | Studio desktop: image, video, cinema, lip sync, audio; 600+ model via MuAPI; mesin lokal sd.cpp + Wan2GP | Long video → Shorts 9:16: deteksi momen viral, reframing, subtitle, dubbing |
| Kategori | Inferensi video lokal | UI all-in-one | Auto-clipping |
| Gratis? | Ya | UI gratis; model cloud butuh akun MuAPI (kredit); mesin lokal gratis | Self-host gratis tanpa watermark; Cloud free 20 mnt/bln dengan watermark |
| Open Source? | Ya (lisensi khusus, bukan OSI) | Ya | Ya |
| API | MCP server **[belum terverifikasi]** | MuAPI | REST + MCP (`/mcp`) |
| Self-hosting | Ya | Ya | Ya (Docker, 8 GB+ RAM) |
| Hardware | Mulai 6 GB VRAM untuk HunyuanVideo 1.5 (README resmi) | Mac M-series untuk sd.cpp; NVIDIA/AMD untuk Wan2GP | CPU + unduhan model |
| Kualitas | Kualitas model yang dijalankan; fokus pada efisiensi VRAM | Bergantung model | Contoh nyata di README (video berlisensi CC BY) |
| Aktivitas | Push 2 Des 2026; 12.513 stars | Push 3 Des 2026; 37.495 stars | Push 3 Des 2026; 10.210 stars |
| Lisensi | WanGP Community License 2.0: gratis termasuk di dalam perusahaan, boleh jual output, **dilarang menjual WanGP/white-label/API berbayar** tanpa lisensi | MIT | MIT |
| GitHub | [deepbeepmeep/WanGP](https://github.com/deepbeepmeep/WanGP) | [Anil-matcha/Open-Generative-AI](https://github.com/Anil-matcha/Open-Generative-AI) | [mutonby/openshorts](https://github.com/mutonby/openshorts) |
| Website | — | [muapi.ai/open-generative-ai](https://muapi.ai/open-generative-ai) | [openshorts.app](https://www.openshorts.app) |
| Dokumentasi | README | README | README |

**Penting tentang Open Generative AI:** README menyebut "free & open-source", tetapi 600+ model cloud berjalan di atas **MuAPI** (layanan agregator berbayar). Yang benar-benar gratis hanya mesin lokal: `sd.cpp` (gambar) dan Wan2GP (video). Versi hosted-nya menawarkan akun gratis untuk mulai, tetapi itu layanan MuAPI, bukan bagian open-source.

**OpenShorts:** self-host gratis, tetapi fitur AI wajib Gemini; voice/dubbing ElevenLabs; AI actor fal.ai; auto-posting Upload-Post — semuanya BYOK (kunci Anda sendiri). Gemini API punya free tier (bagian 5), jadi jalur ini bisa nyaris Rp0.

| Aspek | **MoneyPrinterTurbo** | **VoiceStudio** | **OpenCut** | **Concat** |
|---|---|---|---|---|
| Fungsi | Topik → video: skrip, stock footage, voiceover, subtitle, musik | Studio suara lokal: clone, design, dubbing, dikte, transkripsi, narasi | Editor video open-source (alternatif CapCut) | Editor video desktop: auto-caption, voice isolation, TTS, background removal |
| Kategori | Faceless video | Audio | Editing | Editing |
| Gratis? | Ya; bisa 100% gratis dengan Ollama + Edge TTS + Pexels/Pixabay | App gratis; Pro berbayar (lisensi komersial); Cloud "coming soon" | Ya | Ya; lisensi komersial tersedia untuk closed-source |
| Open Source? | Ya | Ya | Ya | Ya |
| API | Ya (Web UI + API), Docker | API lokal, MCP, CLI | Sedang ditulis ulang (Editor API, MCP, headless) | MCP server + JSON-RPC API |
| Self-hosting | Ya | Ya | Ya | Ya (desktop) |
| Hardware | 4 core CPU, 4 GB RAM, tanpa GPU (README) | CPU bisa; GPU CUDA/ROCm/Vulkan opsional | — | — |
| Kualitas | Video HD 9:16/16:9/1:1 | Klaim README: 646 bahasa | — | 4K 60fps 10-bit |
| Aktivitas | Push 3 Des 2026; 147.385 stars | Push 3 Des 2026; 122.058 stars; dibuat 9 Apr 2026 | Push 24 Sep 2026; 99.807 stars | Push 3 Des 2026; 24.328 stars; dibuat 25 Agu 2026 (beta) |
| Lisensi | MIT | AGPL-3.0; **bobot default OmniVoice CC-BY-NC** | MIT | AGPL-3.0-or-later |
| GitHub | [harry0703/MoneyPrinterTurbo](https://github.com/harry0703/MoneyPrinterTurbo) | [debpalash/VoiceStudio](https://github.com/debpalash/VoiceStudio) | [opencut-app/OpenCut](https://github.com/opencut-app/OpenCut) | [jub0t/Concat](https://github.com/jub0t/Concat) |
| Website | — | [voicestudio.sh](https://voicestudio.sh) | [opencut.app](https://opencut.app) | — |
| Dokumentasi | README | `docs/feature-catalog.md`, `docs/speech-platform.md` | README | README |

**Catatan MoneyPrinterTurbo:** README didominasi sponsor API berbayar (MiniMax, Seedance, Ofox, APIMart, dll.). Jalur gratisnya: LLM lokal via Ollama, Edge TTS (tanpa kunci — tetapi lihat catatan hukum di 4.5), stock Pexels/Pixabay (kunci gratis).

**Catatan OpenCut:** sedang ditulis ulang dari nol (Rust core, MCP server, headless mode). Versi yang bisa dipakai sekarang adalah `opencut-classic`.

| Aspek | **Pixelle-Video** | **AI-Youtube-Shorts-Generator** | **ShortGPT** | **MoneyPrinterV2** |
|---|---|---|---|---|
| Fungsi | Topik → video dengan ilustrasi & video AI (bukan stock) | Long video → klip (Whisper + LLM + auto-crop) | Otomasi channel Shorts/TikTok | Otomasi Shorts + Twitter + affiliate |
| Gratis? | Ya | Ya | Ya | Ya |
| Open Source? | Ya | Ya | Ya | Ya |
| API | **[belum terverifikasi]** | Mode API butuh `MUAPI_API_KEY`; mode lokal butuh OpenAI/Gemini + ffmpeg | — | — |
| Self-hosting | Ya | Ya | Ya | Ya |
| Hardware | **[belum terverifikasi]** | CPU | CPU | CPU |
| Kualitas | **[belum terverifikasi]** | — | — | — |
| Aktivitas | Push 14 Jun 2026; 30.691 stars | Push 30 Nov 2026; 6.695 stars | **Push 10 Feb 2025 (stale)** | Push 15 Sep 2026; 32.660 stars |
| Lisensi | Apache-2.0 | MIT | MIT | AGPL-3.0 |
| GitHub | [ATH-MaaS/Pixelle-Video](https://github.com/ATH-MaaS/Pixelle-Video) | [Anil-matcha/AI-Youtube-Shorts-Generator](https://github.com/Anil-matcha/AI-Youtube-Shorts-Generator) | [RayVentura/ShortGPT](https://github.com/RayVentura/ShortGPT) | [FujiwaraChoki/MoneyPrinterV2](https://github.com/FujiwaraChoki/MoneyPrinterV2) |

**Proyek kecil/eksperimental yang layak dilirik:**

| Nama | Fungsi | Lisensi | Aktivitas | GitHub |
|---|---|---|---|---|
| OpenCut-AI | Editor self-hosted: transkripsi, edit-by-text, voice clone, script-to-video | MIT | 284 stars; push 23 Sep 2026 | [Ekaanth/OpenCut-AI](https://github.com/Ekaanth/OpenCut-AI) |
| MakeMyClip/editor | CLI + MCP server: hapus jeda, edit via transkrip, caption (whisper.cpp lokal + FFmpeg) | MIT | 75 stars; push 2 Des 2026 | [MakeMyClip/editor](https://github.com/MakeMyClip/editor) |
| InvokeAI | UI gambar dengan workflow | Apache-2.0 | 29.222 stars; push 3 Des 2026 | [invoke-ai/InvokeAI](https://github.com/invoke-ai/InvokeAI) |
| SwarmUI | UI ComfyUI-friendly | MIT | 4.846 stars; push 1 Des 2026 | [mcmonkeyprojects/SwarmUI](https://github.com/mcmonkeyprojects/SwarmUI) |
| LTX Desktop | App desktop untuk LTX 2.5 Fast / 2.3 Fast lokal | App Apache-2.0; bobot LTX-2.x Community License | **[repo belum diverifikasi]** | [ltx.io](https://ltx.io) |

### 2.2 Platform komersial dengan free tier (pengganti langsung, bukan open source)

Semua angka di bawah dari halaman vendor atau ulasan yang memuat tautan sumber, diperiksa Nov–Des 2026. **Kuota berubah sering; verifikasi ulang sebelum membangun di atasnya.** Mayoritas adalah aplikasi konsumen, bukan API.

| Platform | Yang gratis | Batasan | Sumber |
|---|---|---|---|
| **Google Flow** (Veo 3.1) | 50 kredit/hari, dengan atau tanpa langganan | Veo 3.1 Lite = 10 kredit/klip (~5 klip/hari 720p); Fast = 20; Quality = 100. Watermark SynthID; non-subscriber bisa tidak bisa generate saat jam sibuk. **API Veo tidak punya free tier** | [4](https://wavespeed.ai/blog/posts/best-free-ai-video-generators-2026/), [3](https://inferencehub.org/blog/free-ai-credits-that-reset-2026), [2](https://nexodatech.com/veo-3-1-free-tier-video-limits/) |
| **Dreamina** (Seedance 2.0) | 120 kredit/hari (akun AS) | 720p; Mini 5 kredit/dtk, Fast 8, Pro 17; kuota berbeda per wilayah | [4](https://wavespeed.ai/blog/posts/best-free-ai-video-generators-2026/) |
| **Kling** | Kredit awal untuk akun baru, tanpa kartu | Watermark, di bawah 1080p; non-komersial untuk akun gratis (menurut pihak ketiga) | [3](https://wavespeed.ai/blog/posts/best-free-ai-video-generators-2026/) |
| **Hailuo** (MiniMax) | Paket selamat datang sekali pakai, kedaluwarsa 3 hari | 3 antrean, 1 video sekaligus; watermark | [3](https://wavespeed.ai/blog/posts/best-free-ai-video-generators-2026/) |
| **PixVerse** | 30 kredit/hari | 540p, watermark; klip 5 dtk V6 = 38 kredit | [5](https://overchat.ai/ai-hub/best-free-ai-video-generators) |
| **HeyGen** | 3 video/bln, ≤1 menit | — | [5](https://www.datacamp.com/blog/free-ai-tools) |
| **Synthesia** | 10 menit/bln, 9 avatar | — | [5](https://www.datacamp.com/blog/free-ai-tools) |
| **ElevenLabs** | 10.000 karakter/bln (~2–3 menit narasi) | Atribusi wajib; musik & SFX terbatas | `docs/PROVIDERS.md` OpenMontage |
| **Google Vids** | 6 klip AI/bln + 50 kredit/bln (akun personal) | — | [2](https://nexodatech.com/veo-3-1-free-tier-video-limits/) |
| **HyperFrames Studio** | Free plan, 20.000 kredit awal | Render lokal tetap gratis tanpa batas; cloud export tidak termasuk | [2](https://hyperframes.heygen.com/faq) |
| **OpenShorts Cloud** | Video pertama utuh s.d. 60 mnt, lalu 20 mnt/bln | Watermark | README OpenShorts |

---

## 3. Daftar Repository GitHub Terbaik

Data diverifikasi via GitHub API pada 3 Des 2026. "Push" = tanggal push terakhir.

### 3.1 Orkestrasi, komposisi, dan editing

| Repository | Stars | Lisensi | Push | Peran |
|---|---|---|---|---|
| [Comfy-Org/ComfyUI](https://github.com/Comfy-Org/ComfyUI) | 149.762 | GPL-3.0 | 3 Des 2026 | Engine inference + API |
| [Comfy-Org/ComfyUI-Manager](https://github.com/Comfy-Org/ComfyUI-Manager) | 17.009 | GPL-3.0 | 3 Des 2026 | Manajer custom node |
| [OpenMontageInc/OpenMontage](https://github.com/OpenMontageInc/OpenMontage) | 85.249 | AGPLv3 | 1 Des 2026 | Produksi video agentik |
| [heygen-com/hyperframes](https://github.com/heygen-com/hyperframes) | 95.112 | Apache-2.0 | 3 Des 2026 | HTML → video |
| [opencut-app/OpenCut](https://github.com/opencut-app/OpenCut) | 99.807 | MIT | 24 Sep 2026 | Editor video |
| [jub0t/Concat](https://github.com/jub0t/Concat) | 24.328 | AGPL-3.0 | 3 Des 2026 | Editor video desktop + MCP |
| [deepbeepmeep/WanGP](https://github.com/deepbeepmeep/WanGP) | 12.513 | WanGP Community License 2.0 | 2 Des 2026 | Inferensi video low-VRAM |
| [kijai/ComfyUI-WanVideoWrapper](https://github.com/kijai/ComfyUI-WanVideoWrapper) | 6.849 | Apache-2.0 | 13 Nov 2026 | Node Wan untuk ComfyUI |
| [n8n-io/n8n](https://github.com/n8n-io/n8n) | 212.966 | Sustainable Use License | 3 Des 2026 | Otomasi workflow low-code |
| [activepieces/activepieces](https://github.com/activepieces/activepieces) | 25.854 | MIT (core) | 3 Des 2026 | Alternatif n8n yang MIT |
| [langchain-ai/langgraph](https://github.com/langchain-ai/langgraph) | 45.764 | MIT | 3 Des 2026 | Orkestrasi agent |
| [ollama/ollama](https://github.com/ollama/ollama) | 188.976 | MIT | 3 Des 2026 | LLM lokal |
| [Zulko/moviepy](https://github.com/Zulko/moviepy) | 15.254 | MIT | 26 Agu 2026 | Editing video Python |
| [mifi/editly](https://github.com/mifi/editly) | 5.669 | MIT | 12 Mei 2025 (stale) | Editing video Node.js |
| [WyattBlue/auto-editor](https://github.com/WyattBlue/auto-editor) | 6.280 | Unlicense | 30 Nov 2026 | Hapus jeda otomatis |
| [chidiwilliams/buzz](https://github.com/chidiwilliams/buzz) | 23.271 | MIT | 3 Des 2026 | Transkripsi & subtitle desktop |
| [MakeMyClip/editor](https://github.com/MakeMyClip/editor) | 75 | MIT | 2 Des 2026 | Editor untuk agent |

### 3.2 Model video, gambar, dan animasi

| Repository | Stars | Lisensi | Push | Peran |
|---|---|---|---|---|
| [Wan-Video/Wan2.2](https://github.com/Wan-Video/Wan2.2) | 19.142 | Apache-2.0 | 21 Sep 2026 | T2V/I2V 480p–720p |
| [Wan-Video/Wan2.1](https://github.com/Wan-Video/Wan2.1) | 17.552 | Apache-2.0 | 5 Mar 2026 | T2V/I2V; model 1.3B hemat VRAM |
| [Wan-Video/Wan-Animate-2](https://github.com/Wan-Video/Wan-Animate-2) | 394 | Apache-2.0 | 8 Agu 2026 | Animasi karakter |
| [Tencent-Hunyuan/HunyuanVideo-1.5](https://github.com/Tencent-Hunyuan/HunyuanVideo-1.5) | 4.630 | Tencent Hunyuan Community License | 10 Apr 2026 | T2V/I2V 8.3B |
| [Lightricks/LTX-2](https://github.com/Lightricks/LTX-2) | 10.499 | Kode Apache-2.0; bobot LTX-2.x Community License | 24 Nov 2026 | Video + audio sinkron |
| [kandinskylab/kandinsky-6](https://github.com/kandinskylab/kandinsky-6) | 349 | MIT | 2 Des 2026 | Video + audio 44 kHz + lip sync |
| [meituan-longcat/LongCat-Video](https://github.com/meituan-longcat/LongCat-Video) | 9.844 | MIT | 15 Nov 2026 | Video 13.6B |
| [SandAI-org/MAGI-2-preview](https://github.com/SandAI-org/MAGI-2-preview) | 943 | Apache-2.0 | 6 Agu 2026 | 114B MoE, 8 GPU Hopper |
| [Robbyant/lingbot-video](https://github.com/Robbyant/lingbot-video) | 1.005 | Apache-2.0 | 17 Sep 2026 | Video MoE |
| [zai-org/CogVideo](https://github.com/zai-org/CogVideo) | 13.245 | Apache-2.0 | 4 Nov 2025 | CogVideoX |
| [genmoai/mochi](https://github.com/genmoai/mochi) | 3.772 | Apache-2.0 | 22 Okt 2026 | Mochi 1 |
| [ali-vilab/VACE](https://github.com/ali-vilab/VACE) | 4.085 | Apache-2.0 | 17 Okt 2025 | Kontrol video all-in-one |
| [lllyasviel/FramePack](https://github.com/lllyasviel/FramePack) | 17.414 | Apache-2.0 | 16 Okt 2025 | I2V hemat VRAM |
| [Tongyi-MAI/Z-Image](https://github.com/Tongyi-MAI/Z-Image) | 12.206 | Apache-2.0 | 9 Feb 2026 | Gambar 6B, 8 langkah |
| [QwenLM/Qwen-Image](https://github.com/QwenLM/Qwen-Image) | 8.514 | Apache-2.0 | 10 Feb 2026 | Gambar + edit 20B |
| [black-forest-labs/flux2](https://github.com/black-forest-labs/flux2) | 2.917 | Apache-2.0 (repo); lisensi per model | 12 Mar 2026 | FLUX.2 klein 4B/9B, dev |
| [leejet/stable-diffusion.cpp](https://github.com/leejet/stable-diffusion.cpp) | 8.187 | MIT | 2 Des 2026 | Inferensi C++ (4 GB VRAM untuk Z-Image) |
| [modelscope/DiffSynth-Studio](https://github.com/modelscope/DiffSynth-Studio) | 13.462 | Apache-2.0 | 1 Des 2026 | Training & inference |
| [ByteDance-Seed/SeedVR](https://github.com/ByteDance-Seed/SeedVR) | 1.479 | Apache-2.0 | 27 Jan 2026 | Upscale/restorasi video |
| [OpenImagingLab/FlashVSR](https://github.com/OpenImagingLab/FlashVSR) | 1.988 | Apache-2.0 | 16 Okt 2026 | Upscale video streaming |
| [hzwer/Practical-RIFE](https://github.com/hzwer/Practical-RIFE) | 1.060 | MIT | 27 Agu 2026 | Interpolasi frame |
| [xinntao/Real-ESRGAN](https://github.com/xinntao/Real-ESRGAN) | 37.873 | BSD-3-Clause | 6 Agu 2024 (stale) | Upscale gambar/frame |

### 3.3 Audio, suara, dan lip sync

| Repository | Stars | Lisensi | Push | Peran |
|---|---|---|---|---|
| [openai/whisper](https://github.com/openai/whisper) | 114.074 | MIT | 31 Agu 2026 | STT |
| [SYSTRAN/faster-whisper](https://github.com/SYSTRAN/faster-whisper) | 27.206 | MIT | 25 Nov 2026 | STT cepat (CTranslate2) |
| [ggml-org/whisper.cpp](https://github.com/ggml-org/whisper.cpp) | 55.828 | MIT | 1 Des 2026 | STT di CPU/edge |
| [m-bain/whisperX](https://github.com/m-bain/whisperX) | 26.448 | BSD-2-Clause | 21 Nov 2026 | STT + timestamp kata |
| [QwenLM/Qwen3-ASR](https://github.com/QwenLM/Qwen3-ASR) | 3.976 | Apache-2.0 | 26 Jun 2026 | ASR |
| [QwenAudio/SenseVoice](https://github.com/QwenAudio/SenseVoice) | 9.865 | MIT | 2 Des 2026 | ASR multibahasa |
| [hexgrad/kokoro](https://github.com/hexgrad/kokoro) | 10.549 | Apache-2.0 | 6 Agu 2025 | TTS 82M |
| [OHF-Voice/piper1-gpl](https://github.com/OHF-Voice/piper1-gpl) | 6.506 | GPL-3.0 | 2 Des 2026 | TTS offline |
| [supertone-oss-archive/supertonic](https://github.com/supertone-oss-archive/supertonic) | 13.761 | Kode MIT; bobot OpenRAIL-M | 9 Sep 2026 (**diarsipkan**) | TTS on-device, 31 bahasa |
| [QwenAudio/CosyVoice](https://github.com/QwenAudio/CosyVoice) | 24.614 | Apache-2.0 | 25 Mei 2026 | TTS + cloning |
| [resemble-ai/chatterbox](https://github.com/resemble-ai/chatterbox) | 28.397 | MIT | 4 Nov 2026 | TTS + cloning (**retired**) |
| [myshell-ai/OpenVoice](https://github.com/myshell-ai/OpenVoice) | 38.372 | MIT | 19 Apr 2025 | Tone-color cloning |
| [myshell-ai/MeloTTS](https://github.com/myshell-ai/MeloTTS) | 7.739 | MIT | 24 Des 2024 | TTS multibahasa |
| [kyutai-labs/pocket-tts](https://github.com/kyutai-labs/pocket-tts) | 10.490 | MIT | 1 Des 2026 | TTS ringan |
| [microsoft/VibeVoice](https://github.com/microsoft/VibeVoice) | 57.675 | MIT | 8 Okt 2026 | TTS multi-pembicara |
| [OpenMOSS/MOSS-TTSD](https://github.com/OpenMOSS/MOSS-TTSD) | 1.430 | Apache-2.0 | 1 Des 2026 | Dialog panjang |
| [SparkAudio/Spark-TTS](https://github.com/SparkAudio/Spark-TTS) | 10.974 | Apache-2.0 | 9 Apr 2025 | TTS + cloning |
| [canopyai/Orpheus-TTS](https://github.com/canopyai/Orpheus-TTS) | 6.421 | Apache-2.0 | 5 Des 2025 | TTS ekspresif |
| [Zyphra/ZONOS3-Mini](https://github.com/Zyphra/ZONOS3-Mini) | 351 | MIT | 19 Nov 2026 | TTS cloning kompak |
| [nari-labs/dia2](https://github.com/nari-labs/dia2) | 1.192 | Apache-2.0 | 29 Nov 2025 | TTS dialog |
| [SWivid/F5-TTS](https://github.com/SWivid/F5-TTS) | 15.715 | Kode MIT; **bobot CC-BY-NC** | 26 Nov 2026 | TTS cloning |
| [k2-fsa/OmniVoice](https://github.com/k2-fsa/OmniVoice) | 17.697 | Kode Apache-2.0; **bobot CC-BY-NC** | 23 Nov 2026 | Cloning 600+ bahasa |
| [neuphonic/neutts](https://github.com/neuphonic/neutts) | 6.349 | NeuTTS Open License (komersial terbatas) | 30 Jul 2026 | TTS cloning |
| [index-tts/index-tts](https://github.com/index-tts/index-tts) | 25.390 | bilibili Model Use License | 29 Sep 2026 | TTS zero-shot |
| [ACE-Music/ACE-Step](https://github.com/ACE-Music/ACE-Step) | 5.151 | Apache-2.0 | 15 Feb 2026 | Musik dengan vokal |
| [ASLP-lab/DiffRhythm](https://github.com/ASLP-lab/DiffRhythm) | 2.380 | Apache-2.0 | 27 Nov 2025 | Lagu penuh |
| [facebookresearch/audiocraft](https://github.com/facebookresearch/audiocraft) | 23.997 | Kode MIT; **bobot CC-BY-NC** | 3 Mar 2026 | MusicGen, AudioGen |
| [Stability-AI/stable-audio-tools](https://github.com/Stability-AI/stable-audio-tools) | 3.923 | Kode MIT; bobot Stability Community License | 1 Nov 2026 | Musik & SFX |
| [hkchengrex/MMAudio](https://github.com/hkchengrex/MMAudio) | 2.356 | Kode MIT; **bobot CC-BY-NC** | 23 Feb 2026 | SFX sinkron video |
| [Tencent-Hunyuan/HunyuanVideo-Foley](https://github.com/Tencent-Hunyuan/HunyuanVideo-Foley) | 1.110 | Tencent Hunyuan Community License | 28 Sep 2025 | SFX dari video |
| [TMElyralab/MuseTalk](https://github.com/TMElyralab/MuseTalk) | 7.126 | MIT | 30 Nov 2026 | Lip sync real-time |
| [bytedance/LatentSync](https://github.com/bytedance/LatentSync) | 6.371 | Apache-2.0 | 20 Jun 2025 | Lip sync 512px |
| [MeiGen-AI/InfiniteTalk](https://github.com/MeiGen-AI/InfiniteTalk) | 8.520 | Apache-2.0 | 22 Mei 2026 | Talking video |
| [antgroup/echomimic](https://github.com/antgroup/echomimic) | 4.341 | Apache-2.0 | 17 Nov 2026 | Avatar bicara |
| [Omni-Avatar/OmniAvatar](https://github.com/Omni-Avatar/OmniAvatar) | 1.876 | Apache-2.0 | 6 Agu 2025 | Avatar audio-driven |
| [KlingAIResearch/LivePortrait](https://github.com/KlingAIResearch/LivePortrait) | 19.669 | MIT | 1 Jun 2026 | Animasi potret |
| [Tencent-Hunyuan/HunyuanVideo-Avatar](https://github.com/Tencent-Hunyuan/HunyuanVideo-Avatar) | 2.236 | Tencent Hunyuan Community License | 16 Des 2025 | Avatar |
| [Rudrabha/Wav2Lip](https://github.com/Rudrabha/Wav2Lip) | 13.303 | **Non-komersial** | 22 Jun 2025 | Lip sync (riset saja) |

---

## 4. Daftar Model AI Open Source

Kecuali dinyatakan lain, semua model di bawah: **Gratis** (bobot dapat diunduh), **Open Source** (kode terbuka), **Self-hosting** bisa, **API** tersedia melalui library resmi (Diffusers/Transformers) atau ComfyUI.

### 4.1 Video generation (Text-to-Video & Image-to-Video)

| Model | Fungsi | Lisensi bobot | VRAM (sumber) | Kualitas | Status | Link |
|---|---|---|---|---|---|---|
| **Wan 2.2 TI2V-5B** | T2V + I2V, 720p 24fps, 5 dtk | Apache-2.0 | **24 GB** (README resmi, dengan offload) | 5 dtk 720p <9 menit di GPU konsumen (model card) | Push 21 Sep 2026; 19.142 stars | [GitHub](https://github.com/Wan-Video/Wan2.2) · [HF](https://huggingface.co/Wan-AI/Wan2.2-TI2V-5B) |
| **Wan 2.2 T2V/I2V-A14B** | T2V/I2V 480p/720p, MoE 27B | Apache-2.0 | **80 GB** single-GPU (README) | Kualitas lebih tinggi; 5 dtk | Sama | [GitHub](https://github.com/Wan-Video/Wan2.2) |
| **Wan 2.1 1.3B** | T2V 480p | Apache-2.0 | ~8 GB **[belum terverifikasi]** | Kualitas rendah, cocok untuk draft | Push 5 Mar 2026 | [GitHub](https://github.com/Wan-Video/Wan2.1) |
| **HunyuanVideo 1.5** | T2V + I2V 480p/720p, 8.3B, upscaler ke 1080p | Tencent Hunyuan Community License (**eksklusi UE, Inggris, Korsel**) | **14 GB** dengan offloading (README); 6 GB via WanGP (README) | 480p I2V step-distilled: **75 detik** di RTX 4090 (README) | Push 10 Apr 2026 | [GitHub](https://github.com/Tencent-Hunyuan/HunyuanVideo-1.5) |
| **LTX-2.5** (22B) | T2V + I2V + audio sinkron, multi-shot, upscaler 2× | LTX-2.x Community License (**gratis <$10 jt pendapatan/tahun**) | 32 GB (Lightricks) [1](https://www.cinemadrop.com/blog/open-source-ai-video-generator) | Klaim penulis: audio+video satu pass; belum ada benchmark independen | Rilis 11 Agu 2026; push 24 Nov 2026 | [GitHub](https://github.com/Lightricks/LTX-2) · [Model](https://ltx.io/model/ltx-2-5) |
| **Kandinsky 6.0 Video Lite (3B) / Pro (29B)** | T2V + I2V + audio 44 kHz + lip sync; SR ke 1080p | **MIT** | Lite: preset 16 GB (angka vendor) [1](https://www.cinemadrop.com/blog/open-source-ai-video-generator); Pro: kelas data-center | Klaim paper: Pro mengungguli LTX 2.5 & Seedance 2.0 untuk kualitas suara | Rilis Okt 2026; push 2 Des 2026 | [GitHub](https://github.com/kandinskylab/kandinsky-6) · [Paper](https://arxiv.org/abs/2610.05608) |
| **LongCat-Video** (13.6B) | T2V/I2V 720p 30fps | MIT | ~54 GB bobot | **[belum terverifikasi]** | Push 15 Nov 2026 | [GitHub](https://github.com/meituan-longcat/LongCat-Video) |
| **MiniMax H3** (33B) | T2V/I2V/ref-to-video 4–15 dtk, 768p, audio 32 kHz stereo | MiniMax H3 Community License (**eksklusi UE, Inggris, Korsel, AS**; >$20 jt/thn perlu izin; atribusi wajib) | BF16: kelas data-center [2](https://vdf.ai/blog/best-local-video-generation-models/); klaim komunitas 12–24 GB dengan kuantisasi **[belum terverifikasi]** | Model terbuka dengan audio sinkron; 11 bahasa dialog | Rilis 2 Agu 2026 | [HF](https://huggingface.co/MiniMaxAI/MiniMax-H3) · [Lisensi](https://huggingface.co/MiniMaxAI/MiniMax-H3/raw/main/LICENSE) |
| **MAGI-2-preview** | 114B MoE (6B aktif), 10 dtk, 1080p + audio | Apache-2.0 | **8 GPU Hopper**, ~307 GB unduhan | Posisi 6 di leaderboard Artificial Analysis (per laporan) [5](https://mmlong818.github.io/ai-pulse/articles/sand-ai-magi-2-preview-open-weights.html) | Push 6 Agu 2026 | [GitHub](https://github.com/SandAI-org/MAGI-2-preview) |
| **LingBot-Video** | Video MoE | Apache-2.0 | **[belum terverifikasi]** | — | Push 17 Sep 2026 | [GitHub](https://github.com/Robbyant/lingbot-video) |
| **CogVideoX** | T2V/I2V 2B/5B | Apache-2.0 | ~10–16 GB **[belum terverifikasi]** | Generasi 2024; tertinggal | Push 4 Nov 2025 | [GitHub](https://github.com/zai-org/CogVideo) |
| **FramePack** | I2V hemat VRAM | Apache-2.0 | ~6 GB **[belum terverifikasi]** | Cocok untuk GPU kecil | Push 16 Okt 2025 | [GitHub](https://github.com/lllyasviel/FramePack) |

**Pilihan praktis:** untuk komersial global tanpa syarat → **Wan 2.2** (Apache-2.0) atau **Kandinsky 6.0 Video Lite** (MIT). Untuk kualitas + audio sinkron dengan GPU 32 GB → **LTX-2.5**. Untuk GPU 14–24 GB → **HunyuanVideo 1.5** (perhatikan eksklusi wilayah).

### 4.2 Image generation & editing

| Model | Fungsi | Lisensi bobot | VRAM | Kualitas | Link |
|---|---|---|---|---|---|
| **Z-Image Turbo** (6B) | T2I fotorealistik, teks Inggris & Mandarin, 8 langkah | **Apache-2.0** | 16 GB (README); **4 GB** via stable-diffusion.cpp (README) | Sub-detik di H800; 5–10 dtk di kartu 16 GB [1](https://www.thundercompute.com/blog/best-open-source-image-generation-models) | [GitHub](https://github.com/Tongyi-MAI/Z-Image) |
| **FLUX.2 klein 4B** | T2I + edit + multi-referensi, 4 langkah | **Apache-2.0** | ~8 GB (README BFL) | "Sub-second" di GPU konsumen; 4-bit 6–8 GB [3](https://builderai.tools/blog/ai-image-editing-flux-kontext-qwen-image-edit-step1x) | [GitHub](https://github.com/black-forest-labs/flux2) · [HF](https://huggingface.co/black-forest-labs/FLUX.2-klein-4B) |
| **Qwen-Image-2512** (20B) | T2I fotorealistik + teks dalam gambar | **Apache-2.0** | ~16 GB FP8; Q4 GGUF 13,2 GB [3](https://devtoollab.com/blog/open-source-ai-image-generators-self-host) | Unggul untuk tipografi & realisme | [GitHub](https://github.com/QwenLM/Qwen-Image) |
| **Qwen-Image-Edit-2511** (20B) | Edit berbasis instruksi, multi-referensi, LoRA | **Apache-2.0** | Q4 GGUF muat 16 GB [3](https://builderai.tools/blog/ai-image-editing-flux-kontext-qwen-image-edit-step1x) | Konsistensi karakter terbaik di kelas terbuka (per ulasan) | [HF](https://huggingface.co/Qwen/Qwen-Image-Edit-2511) |
| FLUX.2 [dev] (32B) | T2I + edit + 10 referensi | FLUX Non-Commercial | ~32 GB FP8 | Kualitas tertinggi | [HF](https://huggingface.co/black-forest-labs/FLUX.2-dev) |
| FLUX.2 klein 9B | T2I + edit | FLUX Non-Commercial | 18 GB BF16 [3](https://devtoollab.com/blog/open-source-ai-image-generators-self-host) | — | [HF](https://huggingface.co/black-forest-labs/FLUX.2-klein-9B) |
| Qwen-Image 2.1 (7B) | T2I + PNG transparan + edit 10 referensi | Qwen Research License (**non-komersial**) | 16 GB dengan offload | — | [HF](https://huggingface.co/Qwen/Qwen-Image-2.1) |
| FLUX 3 Image Klein (5.6B) | T2I + edit, 8 GB INT8 | FLUX Kommunity License (komersial <$5 jt) **[belum terverifikasi dari sumber resmi]** | 8 GB INT8 (klaim vendor) | — | **[belum terverifikasi]** |

**Pilihan praktis:** **Z-Image Turbo** untuk kecepatan dan lisensi bersih; **FLUX.2 klein 4B** untuk editing + multi-referensi (konsistensi karakter); **Qwen-Image-Edit-2511** untuk editing instruksi dan konsistensi karakter paling stabil.

### 4.3 Character consistency

| Metode | Cara kerja | Lisensi | VRAM | Catatan |
|---|---|---|---|---|
| **FLUX.2 klein 4B multi-reference** | Model membaca beberapa gambar referensi secara native | Apache-2.0 | ~8–13 GB | Paling sederhana; tanpa LoRA. ComfyUI punya template edit bawaan [1](https://iimagined.ai/blog/consistent-character-without-lora) |
| **Qwen-Image-Edit-2511** | Edit multi-gambar (orang+orang, orang+produk, orang+scene) | Apache-2.0 | 16 GB (Q4) | Drift gambar paling rendah (per ulasan) [3](https://builderai.tools/blog/ai-image-editing-flux-kontext-qwen-image-edit-step1x) |
| **LoRA training** (Z-Image / klein 4B) | Latih 10–30 gambar karakter | Ikut model dasar | 24 GB direkomendasikan [4](https://builderai.tools/blog/best-open-source-image-generation-stack-2026) | Hasil paling konsisten; butuh waktu training |
| **Wan-Animate-2 / VACE** | Konsistensi di level video (referensi → video) | Apache-2.0 | 24 GB+ | Untuk karakter yang sudah bergerak |
| PuLID | Injeksi identitas dari satu foto | Bobot Apache-2.0, tetapi butuh InsightFace (**non-komersial**) + FLUX.1 dev (**non-komersial**) | ~12 GB | Jangan dipakai untuk komersial |
| InstantID | IP-Adapter + ControlNet landmark | **Non-komersial** (checkpoint & InsightFace) | — | SDXL saja |
| ComfyUI-PuLID-Flux2 | Adaptasi PuLID untuk FLUX.2 | MIT (node) | — | Eksperimen satu pengembang [2](https://github.com/iFayens/ComfyUI-PuLID-Flux2) |

### 4.4 Text-to-Speech & voice cloning

| Model | Fungsi | Lisensi (kode / bobot) | Hardware | Bahasa | Cloning | Status |
|---|---|---|---|---|---|---|
| **Kokoro-82M** | TTS | Apache-2.0 / **Apache-2.0** | CPU atau GPU; 82M parameter | 8 bahasa, 54 suara (v1.0); **tidak ada Indonesia** | Tidak | Push 6 Agu 2025 |
| **Supertonic 3** | TTS on-device (ONNX) | MIT / **OpenRAIL-M** (komersial boleh, dengan pembatasan penggunaan + atribusi) | CPU, tanpa GPU; 99M parameter | **31 bahasa termasuk Indonesia** | Preset saja (10 suara); cloning via Voice Builder | Repo **diarsipkan** 9 Sep 2026 |
| **Piper** (`piper1-gpl`) | TTS offline cepat | GPL-3.0 (engine) / **per suara** | CPU; 40× real-time di M2 | Puluhan lokal; `id_ID-news_tts-medium` | Tidak | Push 2 Des 2026 |
| **CosyVoice 3** (0.5B) | TTS + cloning + instruksi emosi | Apache-2.0 / Apache-2.0 | GPU ringan | 9 bahasa (Tiongkok, Inggris, Jepang, Korsel, Jerman, Spanyol, Prancis, Italia, Rusia) | Ya, lintas bahasa | Push 25 Mei 2026 |
| **Chatterbox** (Turbo/Nano/Multilingual) | TTS + cloning + kontrol emosi | MIT / MIT | Nano: CPU 3× real-time | Multilingual v3: 23+ bahasa | Ya (~10 dtk referensi) | **Retired sejak Agu 2026**; repo arsip |
| **OpenVoice V2 + MeloTTS** | TTS multibahasa + tone-color cloning | MIT / MIT | CPU/GPU ringan | MeloTTS multibahasa | Ya | Push Apr 2025 / Des 2024 |
| **ZONOS3-Mini** | TTS cloning kompak | MIT / Apache-2.0 **[menurut benchmark pihak ketiga]** | GPU | — | Ya | Push 19 Nov 2026 |
| **Pocket TTS** (Kyutai) | TTS ringan | MIT | CPU | — | — | Push 1 Des 2026 |
| **VibeVoice** (Microsoft) | TTS multi-pembicara panjang | MIT | GPU | Inggris, Mandarin | — | Push 8 Okt 2026 |
| **MOSS-TTSD** | Dialog panjang multi-pembicara | Apache-2.0 | GPU | Multibahasa | — | Push 1 Des 2026 |
| **Dia2** | TTS dialog | Apache-2.0 | GPU | — | — | Push 29 Nov 2025 |
| **Spark-TTS** | TTS + cloning | Apache-2.0 | GPU | — | Ya | Push 9 Apr 2025 |
| **Orpheus-TTS** | TTS ekspresif | Apache-2.0 | GPU | — | — | Push 5 Des 2025 |
| F5-TTS | TTS cloning | MIT / **CC-BY-NC** | GPU | Inggris, Mandarin | Ya | Jangan dipakai komersial |
| OmniVoice | Cloning 600+ bahasa | Apache-2.0 / **CC-BY-NC** | GPU | 600+ | Ya | Jangan dipakai komersial |
| MMS-TTS `ind` | TTS Indonesia | **CC-BY-NC 4.0** | CPU/GPU | Indonesia | Tidak | Non-komersial |
| NeuTTS | TTS cloning | NeuTTS Open License (komersial terbatas) | CPU (GGUF) | — | Ya | Perlu lisensi berbayar untuk skala besar |
| IndexTTS | TTS zero-shot | bilibili Model Use License | GPU | — | Ya | Baca lisensi sebelum pakai |

**Untuk bahasa Indonesia:** benchmark independen pada laptop M2 menunjukkan keempat mesin yang diuji (ZONOS3-Mini, Piper id_ID, Supertonic-3, OmniVoice) melafalkan bahasa Indonesia dengan baik; kesalahan utama berasal dari **normalisasi teks** (`Rp15.000`, `5/12/2026`), yang bisa diperbaiki dengan normalizer seperti `zyphra-textnorm` [3](https://github.com/rmaw22/tts-id-bench). Catatan penting: model card Piper `id_ID` menunjuk ke dataset yang lisensinya tidak dinyatakan — [2](https://github.com/jub0t/Concat/pull/383).

**Catatan tentang Edge TTS:** paket Python `edge-tts` memakai endpoint suara Microsoft Edge yang tidak didokumentasikan. Tanpa kunci dan tanpa biaya, tetapi Microsoft mengubah pemeriksaan token pada Okt 2026 dan versi lama kini gagal dengan HTTP 403 [2](https://freeapihub.com/blog/best-free-text-to-speech-apis). Karena bisa rusak kapan saja dan penggunaannya dalam produk berpotensi melanggar ketentuan Microsoft, jangan dipakai untuk produk komersial. Gunakan Kokoro, Supertonic 3, atau Piper.

**Aspek hukum voice cloning:** lisensi model tidak memberi hak atas suara seseorang. Wajib: persetujuan tertulis pemilik suara, simpan bukti persetujuan, beri label audio sintetis, dan patuhi aturan yurisdiksi Anda. Chatterbox menyematkan watermark PerTh secara default; OpenVoice mengharuskan pemberitahuan ke pendengar kecuali ada izin.

### 4.5 Speech-to-text & subtitle otomatis

| Model/alat | Fungsi | Lisensi | Hardware | Catatan |
|---|---|---|---|---|
| **faster-whisper** | STT (CTranslate2) | MIT | CPU (int8) atau GPU | 27.206 stars; aktif |
| **WhisperX** | STT + alignment + timestamp kata | BSD-2-Clause | CPU/GPU | Penting untuk subtitle karaoke |
| **whisper.cpp** | STT di CPU/edge | MIT | CPU | 55.828 stars |
| **Qwen3-ASR** | ASR | Apache-2.0 | GPU | 3.976 stars |
| **SenseVoice** | ASR + deteksi emosi | MIT | CPU/GPU | 9.865 stars |
| **Buzz** | Desktop: transkripsi + subtitle | MIT | CPU/GPU | 23.271 stars |
| **FFmpeg + libass** | Burn-in subtitle (ASS/SRT) | LGPL/GPL | CPU | Hasil akhir |

### 4.6 Musik latar

| Model | Fungsi | Lisensi | VRAM | Kualitas | Link |
|---|---|---|---|---|---|
| **ACE-Step** (3.5B; XL 4B) | Lagu penuh dengan vokal + lirik; 4 menit | **Apache-2.0** (repo & README) | 8 GB (README); XL 12 GB+ dengan offload | 4 menit musik dalam 20 dtk di A100; 9,26 dtk di RTX 3090 (README) | [GitHub](https://github.com/ACE-Music/ACE-Step) |
| **DiffRhythm** | Lagu penuh cepat | Apache-2.0 | **[belum terverifikasi]** | — | [GitHub](https://github.com/ASLP-lab/DiffRhythm) |
| **YuE** (v1) | Lagu penuh dengan vokal | Apache-2.0 (v1); YuE2: CC-BY-NC | 16 GB+ | 3–4 menit; lambat | **[repo belum diverifikasi]** |
| **MusicGen** | Instrumental 30 dtk | Kode MIT; **bobot CC-BY-NC** | ~12–16 GB | Tanpa vokal | [GitHub](https://github.com/facebookresearch/audiocraft) |
| **Stable Audio Open 1.5 / 3.0** | Loop, tekstur, SFX; 47 dtk | Stability AI Community License (**komersial <$1 jt/thn**, perlu registrasi) | ~12 GB | — | [GitHub](https://github.com/Stability-AI/stable-audio-tools) |

### 4.7 Sound effects

| Model | Fungsi | Lisensi | VRAM | Catatan |
|---|---|---|---|---|
| **HunyuanVideo-Foley** | SFX sinkron dari video + teks, 48 kHz | Tencent Hunyuan Community License | XXL: 20 GB (12 GB offload); XL: 16 GB (8 GB offload) — README | Push 28 Sep 2025 |
| **Stable Audio Open** | SFX & loop dari teks | Stability Community License | ~12 GB | 47 dtk |
| MMAudio | SFX sinkron video (8 dtk) | Kode MIT; **bobot CC-BY-NC** | ~6 GB | Non-komersial |
| AudioGen (AudioCraft) | SFX dari teks | Kode MIT; **bobot CC-BY-NC** | — | Non-komersial |
| AudioLDM / AudioLDM 2 | SFX dari teks | **CC-BY-NC-SA** | 8 GB | Non-komersial |
| TangoFlux | SFX 30 dtk cepat | Non-komersial | — | Riset |
| **Pustaka CC0** (Kenney, Freesound filter CC0) | SFX siap pakai | CC0 | — | Aman secara komersial; lihat [4](https://github.com/Gharib89/skills/issues/655) |

### 4.8 Lip sync

| Model | Fungsi | Lisensi | VRAM | Kualitas | Catatan |
|---|---|---|---|---|---|
| **MuseTalk 1.5** | Lip sync real-time, 256×256 | **MIT** (kode & bobot; komersial boleh) | ~4 GB (uji pihak ketiga: 8 dtk klip ≈ 5 menit di RTX 3050 Ti) | 30fps+ di V100 | Detail wajah bisa hilang; tambahkan GFPGAN [3](https://nexgpu.net/en/models/wav2lip/) |
| **LatentSync 1.6** | Lip sync difusi, 512×512 | **Apache-2.0** (kode); lisensi bobot **[belum terverifikasi]** | **18 GB** (1.5: 8 GB) — README | Paling tajam di antara model terbuka | Push terakhir 20 Jun 2025 |
| **InfiniteTalk** | Talking video (kepala + badan bergerak) | Apache-2.0 | 14B di Wan2.1; 480p/720p | Cocok untuk dubbing seluruh klip | Push 22 Mei 2026 |
| **Wan-Animate-2** | Animasi/penggantian karakter | Apache-2.0 | 24 GB+ | — | Push 8 Agu 2026 |
| **EchoMimic** | Avatar bicara | Apache-2.0 | — | — | Push 17 Nov 2026 |
| **OmniAvatar** | Avatar audio-driven | Apache-2.0 | — | — | Push 6 Agu 2025 |
| **LivePortrait** | Animasi potret (ekspresi, pose) | MIT | — | — | Push 1 Jun 2026 |
| Wav2Lip | Lip sync 96×96 | **Non-komersial** | <4 GB | Paling sinkron tapi buram | Jangan dipakai komersial |

### 4.9 Upscaling & interpolasi video

| Model | Fungsi | Lisensi | VRAM | Catatan |
|---|---|---|---|---|
| **SeedVR2 3B / 7B** | Restorasi + upscale video, satu langkah difusi | **Apache-2.0** | ≤8 GB: GGUF Q4 + BlockSwap + VAE tiling; 12–16 GB: FP8; 24 GB+: FP16 [4](https://huggingface.co/numz/SeedVR2_comfyUI) | Kualitas restorasi terbaik di antara open-source (uji pihak ketiga) [1](https://www.videoproc.com/video-editor/open-source-video-upscaler.htm) |
| **FlashVSR** | Upscale video streaming real-time | Apache-2.0 | Tiny/Full + tiling | Push 16 Okt 2026 |
| **Real-ESRGAN** | Upscale per-frame | BSD-3-Clause | Ringan | Push terakhir 6 Agu 2024; bisa flicker untuk video |
| **RIFE v4.25/4.26** | Interpolasi frame | MIT | Ringan | ComfyUI 0.26+ punya node inti `FrameInterpolate` [2](https://artokun.mintlify.app/blog/video-upscale-comfyui) |
| **FILM** | Interpolasi untuk gerak besar | Apache-2.0 | Ringan | Node inti ComfyUI |

**Urutan pipeline yang benar:** turunkan resolusi dulu → SeedVR2 → RIFE → encode [2](https://artokun.mintlify.app/blog/video-upscale-comfyui).

---

## 5. Daftar API dan Free Tier

| Layanan | Gratis? | Kuota gratis | Kartu kredit? | Catatan | Sumber |
|---|---|---|---|---|---|
| **Gemini API** (Google AI Studio) | Ya, untuk model tertentu | Free tier untuk Gemini 3.8 Flash, 3.6 Flash, 3.5 Flash-Lite, 3.1 Flash-Lite, Gemma 4, model TTS/Transcribe. **Batas RPM/TPM/RPD tidak dipublikasikan; lihat di AI Studio.** Reset tengah malam PT | **Tidak** | Data free tier dipakai Google untuk meningkatkan produk. Model gambar & video (Veo) **tidak** gratis | [1](https://ai.google.dev/gemini-api/docs/rate-limits), [2](https://klymentiev.com/blog/gemini-api-free-tier), [3](https://apidog.com/blog/gemini-api-free-tier/) |
| **Groq** | Ya | Teks (gpt-oss-120b/20b, qwen3.8-27b): 30 RPM, 1.000 RPD, 8K TPM, 200K TPD. Whisper-large-v3: 20 RPM, 2.000 RPD, 7.200 detik audio/jam, 28.800/hari | **Tidak** | Batas per organisasi, bukan per kunci | [1](https://console.groq.com/docs/rate-limits), [2](https://creditforstartups.com/resources/groq-api-key), [3](https://swapbiswas.com/blog/groq-api-key/) |
| **Cloudflare Workers AI** | Ya | **10.000 neuron/hari**, reset 00:00 UTC. Whisper 41,14 neuron/menit audio; MeloTTS 18,63 neuron/menit; FLUX.2 klein 9B 1.363,64 neuron/MP pertama | Tidak (free plan) | Lewat batas → perlu Workers Paid ($5/bln minimum) | [1](https://developers.cloudflare.com/workers-ai/platform/pricing/), [2](https://dev.to/sungwoo_lee_e0f26be4a29fd/cloudflare-workers-ai-10000-free-neurons-a-day-then-0011-4d93) |
| **Hugging Face ZeroGPU** | Ya | **5 menit GPU/hari** (akun gratis), 2 menit tanpa login, 40 menit PRO. Kuota direset 24 jam setelah pemakaian pertama | Tidak | GPU: RTX Pro 6000 Blackwell (48 GB). Akun gratis boleh meng-host 2 ZeroGPU Space | [1](https://huggingface.co/docs/hub/en/spaces-zerogpu) |
| **Hugging Face Inference Providers** | **Tidak lagi** | Sejak 7 Okt 2026 akun gratis tidak mendapat kredit. PRO $9/bln dapat $2 | — | Banyak halaman lama masih menyebut $0,10/bln — sudah tidak berlaku | [1](https://huggingface.co/docs/inference-providers/pricing), [3](https://github.com/robhunter/agentdeals/issues/2732) |
| **Hugging Face Spaces (hosting)** | Ya | Static Spaces gratis; CPU Basic 2 vCPU/16 GB/50 GB (tidur setelah 48 jam). Membuat Gradio/Docker Space baru butuh PRO, kecuali 2 ZeroGPU Space | Tidak | Cocok untuk UI demo | [1](https://huggingface.co/docs/hub/en/spaces-overview), [2](https://huggingface.co/docs/hub/en/spaces-gpus) |
| **fal.ai** | Hanya Sandbox | Sandbox: 15 generasi gratis/hari pada model tertentu tanpa akun (angka dari sumber lain: 5 klip H3 Max/hari untuk pengguna login) | Tidak untuk Sandbox | API: prabayar, tanpa langganan. FLUX.1 schnell $0,003/MP; Wan 3 $0,05–0,20/dtk; Veo 3.1 $0,20/dtk (tanpa audio), $0,40/dtk (audio 1080p); Kling 3.0 Pro $0,112/dtk | [1](https://fal.ai/sandbox), [2](https://vibecoding.gallery/en/tools/fal-ai/), [3](https://myclaw.ai/blog/minimax-h3-free-online) |
| **Pollinations** | Ya (Classic API) | 1 model gambar (JPEG ≤768×768 dengan logo), 1 permintaan per 45 detik per IP; teks 100 balasan/hari per IP | Tidak | Best-effort tanpa jaminan uptime; model lain butuh kunci + kredit | [2](https://github.com/pollinations/pollinations/blob/master/APIDOCS.md), [1](https://agentdeals.dev/vendor/pollinations-ai) |
| **Google Cloud TTS** | Ya | 1 juta karakter/bulan untuk Standard, WaveNet, dan Neural2 (masing-masing terpisah) ≈ 250+ menit narasi | **[belum terverifikasi]** | 700+ suara, 50+ bahasa | `docs/PROVIDERS.md` OpenMontage |
| **ElevenLabs** | Ya | 10.000 karakter/bln | Tidak | Atribusi wajib | `docs/PROVIDERS.md` OpenMontage |
| **Runway** | Kredit awal | 125 kredit sekali pakai (~5 dtk Gen-4); tidak diperbarui | — | **API butuh langganan berbayar** | `docs/PROVIDERS.md` OpenMontage |
| **Together AI** | **Tidak** | Sebelumnya $5 kredit untuk akun baru; sekarang dihentikan | — | Prabayar | `docs/PROVIDERS.md` OpenMontage |
| **Replicate** | **[belum terverifikasi]** | Sumber lama menyebut 125 kredit awal; tidak ada free tier berkelanjutan yang terkonfirmasi | — | Bayar per prediksi | [1](https://videoai.me/blog/free-ai-video-generation-api-developer-guide-2026) |
| **Pexels / Pixabay / Unsplash** | Ya | Kunci API developer gratis | Tidak | Stock footage & gambar; lisensi mengikuti platform | `docs/PROVIDERS.md` OpenMontage |
| **Kaggle Notebooks** | Ya | **30 jam GPU/minggu** (T4×2, 16 GB per kartu), sesi maks 12 jam, TPU 20 jam/minggu | Tidak | Dua T4 adalah dua kartu terpisah, bukan 32 GB | [2](https://fastero.com/blog/kaggle-notebooks), [3](https://nandigamharikrishna.substack.com/p/kaggles-free-gpus-for-ai-experiments) |
| **Google Colab (free)** | Ya | T4 "subject to quota restrictions and availability"; batas tidak dipublikasikan; sesi maks ~12 jam | Tidak | VM dihapus saat interaksi berhenti | [1](https://fastero.com/blog/kaggle-vs-colab) |
| **Cloudflare R2** | Ya | 10 GB-month penyimpanan, 1 juta operasi tulis, 10 juta baca, **egress gratis** | **Ya** (profil tagihan diperlukan, bahkan untuk free tier) [3](https://billiem.uk/posts/free-compute-july-2026/) | S3-compatible | [1](https://nubbo.app/articles/cloudflare-r2-free-tier/), [2](https://www.marktechpost.com/2026/12/02/cheaper-aws-alternatives/) |
| **Backblaze B2** | Ya | 10 GB pertama gratis; egress gratis s.d. 3× rata-rata data tersimpan | Ya | $6,95/TB/bln setelahnya | [2](https://www.marktechpost.com/2026/12/02/cheaper-aws-alternatives/) |
| **Oracle Cloud Always Free** | Ya | 2 VM AMD E2.1.Micro + 1.500 OCPU-jam Ampere A1 (≈2 OCPU/12 GB RAM), 200 GB storage, 10 TB egress/bulan | **Ya** (telepon + kartu) | Kapasitas sering habis; instance idle bisa dicabut | [3](https://billiem.uk/posts/free-compute-july-2026/), [2](https://www.marktechpost.com/2026/12/02/cheaper-aws-alternatives/) |

---

## 6. Perbandingan Kemampuan

| # | Kemampuan | Solusi gratis utama (lokal) | Alternatif gratis (API/free tier) | Lisensi | Hardware |
|---|---|---|---|---|---|
| 1 | Text-to-Video | Wan 2.2 TI2V-5B; Kandinsky 6.0 Lite; LTX-2.5 | Google Flow (50 kredit/hari); Dreamina | Apache-2.0 / MIT / LTX-2.x | 24–32 GB |
| 2 | Image-to-Video | Wan 2.2 TI2V-5B; HunyuanVideo 1.5; FramePack | Google Flow; Dreamina | Apache-2.0 / Tencent / Apache-2.0 | 6–24 GB |
| 3 | Text-to-Image | Z-Image Turbo; FLUX.2 klein 4B | Pollinations Classic; Cloudflare Workers AI | Apache-2.0 | 4–16 GB |
| 4 | Image Editing | Qwen-Image-Edit-2511; FLUX.2 klein 4B | — | Apache-2.0 | 8–16 GB |
| 5 | AI Animation | Wan-Animate-2; VACE; LivePortrait; HyperFrames (2D/SVG) | — | Apache-2.0 / MIT | 8–24 GB |
| 6 | Character Consistency | FLUX.2 klein 4B multi-ref; Qwen-Image-Edit-2511; LoRA | — | Apache-2.0 | 8–24 GB |
| 7 | Story Generation | LLM lokal via Ollama (Qwen3, Llama, Gemma) | Gemini free tier; Groq | MIT (Ollama) | CPU/GPU 8 GB+ |
| 8 | Script Writing | Sama seperti #7 + template JSON scene | Sama | — | — |
| 9 | Storyboard Generation | LLM → JSON scene → Z-Image per scene → contact sheet (OpenMontage punya gerbang persetujuan) | — | — | 8–16 GB |
| 10 | AI Voice Generation | Kokoro; Supertonic 3; Piper; CosyVoice 3 | Cloudflare Workers AI (MeloTTS); Google Cloud TTS (1 jt kar/bln) | Apache-2.0 / OpenRAIL-M / GPL-3.0 | CPU |
| 11 | Text-to-Speech | Sama seperti #10 | Sama | — | CPU |
| 12 | Voice Cloning (dengan persetujuan) | CosyVoice 3; Chatterbox (retired); OpenVoice V2; ZONOS3-Mini; Pocket TTS | — | Apache-2.0 / MIT | CPU–GPU |
| 13 | Sound Effects | Stable Audio Open; HunyuanVideo-Foley; pustaka CC0 | — | Community / Tencent / CC0 | 8–20 GB |
| 14 | Background Music | ACE-Step; DiffRhythm | — | Apache-2.0 | 8–12 GB |
| 15 | Automatic Subtitle | faster-whisper / WhisperX → ASS → FFmpeg libass | Groq Whisper; Cloudflare Whisper | MIT / BSD-2 | CPU |
| 16 | Video Editing | OpenCut; Concat; FFmpeg; auto-editor; HyperFrames | — | MIT / AGPL / LGPL | CPU |
| 17 | Video Upscaling | SeedVR2 3B/7B; FlashVSR | — | Apache-2.0 | 8–24 GB |
| 18 | Video Interpolation | RIFE v4.26; FILM (node inti ComfyUI) | — | MIT / Apache-2.0 | Ringan |
| 19 | Lip Sync | MuseTalk 1.5; LatentSync 1.6; InfiniteTalk; Wan-Animate-2 | — | MIT / Apache-2.0 | 4–24 GB |
| 20 | Automatic Video Composition | HyperFrames; MoviePy; FFmpeg; OpenMontage | — | Apache-2.0 / MIT | CPU |

**Yang tidak bisa digantikan oleh open-source:** kualitas video generatif kelas Sora/Veo/Kling, avatar presenter realistis, dan dukungan pelanggan. Untuk itu, free tier platform komersial (bagian 2.2) atau API berbayar (Opsi C) tetap diperlukan.

---

## 7. Analisis Hardware

### 7.1 Tingkat VRAM

| VRAM | Yang bisa dijalankan | Contoh GPU |
|---|---|---|
| **Tanpa GPU (CPU)** | TTS (Kokoro, Supertonic 3, Piper), STT (faster-whisper, whisper.cpp), LLM kecil via Ollama, komposisi FFmpeg/HyperFrames, subtitle, gambar via stable-diffusion.cpp (lambat) | Laptop apa pun |
| **6–8 GB** | Z-Image via stable-diffusion.cpp (4 GB, README); FLUX.2 klein 4B 4-bit (6–8 GB, pihak ketiga); Wan 2.1 1.3B 480p; HunyuanVideo 1.5 via WanGP (6 GB, README); FramePack; SeedVR2 GGUF Q4; RIFE; MuseTalk 1.5; ACE-Step; Kokoro/Supertonic | RTX 3060 8 GB, RTX 4060 |
| **12–16 GB** | Z-Image Turbo native (16 GB); FLUX.2 klein 4B; Qwen-Image-2512 Q4 GGUF (13,2 GB); Qwen-Image-Edit-2511 Q4; HunyuanVideo 1.5 (14 GB dengan offload); LatentSync 1.5 (8 GB); SeedVR2 FP8; HunyuanVideo-Foley XL offload (8 GB) | RTX 3060 12 GB, RTX 4060 Ti 16 GB, RTX 4070 Ti Super |
| **24 GB** | **Wan 2.2 TI2V-5B (resmi)**; Qwen-Image-2512 FP8; LatentSync 1.6 (18 GB); HunyuanVideo-Foley XXL offload (12 GB); SeedVR2 7B FP16; FLUX.2 dev Q4 GGUF (~19 GB, pihak ketiga); LoRA training Z-Image/klein; InfiniteTalk | RTX 3090, RTX 4090, RTX 5090 (32 GB) |
| **32 GB** | LTX-2.5 (32 GB, Lightricks) | RTX 5090 |
| **48–80 GB** | Wan 2.2 A14B (80 GB single-GPU, README); FLUX.2 dev FP8 (~32 GB); Qwen-Image BF16; Kandinsky 6.0 Pro | RTX A6000, A100, H100 |
| **Multi-GPU / data center** | MAGI-2-preview (8 Hopper, 307 GB); MiniMax H3 BF16; Kandinsky 6.0 Pro | 8× H100 |
| **Apple Silicon** | stable-diffusion.cpp (Metal); LTX Desktop (48 GB+ untuk semua job lokal, 32 GB dengan batas) [3](https://wavespeed.ai/blog/posts/best-free-ai-video-generators-2026/); MLX untuk sebagian model | M1–M4 dengan unified memory besar |

### 7.2 Waktu proses yang diketahui

| Tugas | Hardware | Waktu | Sumber |
|---|---|---|---|
| Wan 2.2 TI2V-5B, 5 dtk 720p | RTX 4090 24 GB | 667 detik (uji independen); "<9 menit" (model card) | [1](https://computingforgeeks.com/run-wan-video-generation-locally/), [2](https://huggingface.co/Wan-AI/Wan2.2-TI2V-5B) |
| HunyuanVideo 1.5 480p I2V step-distilled | RTX 4090 | 75 detik (README) | README |
| Z-Image Turbo | H800 / kartu 16 GB | sub-detik / 5–10 dtk | [1](https://www.thundercompute.com/blog/best-open-source-image-generation-models) |
| ACE-Step, 1 menit musik | A100 / RTX 3090 | 2,2 dtk / 9,26 dtk (README) | README |
| MuseTalk 1.5, klip 8 dtk | RTX 3050 Ti 4 GB | ~5 menit (pihak ketiga) | [3](https://nexgpu.net/en/models/wav2lip/) |
| Piper id_ID | M2 CPU | 40× real-time | [3](https://github.com/rmaw22/tts-id-bench) |

### 7.3 GPU gratis

Kaggle memberi 30 jam/minggu T4×2. T4 jauh lebih lambat daripada RTX 4090 (perkiraan 5–8× untuk beban difusi; **[belum terverifikasi]**), dan dua T4 adalah dua kartu 16 GB terpisah, bukan satu 32 GB. Realistis: beberapa klip video per minggu, bukan produksi harian.

---

## 8. Analisis Biaya

### 8.1 Biaya instalasi

| Komponen | Biaya | Catatan |
|---|---|---|
| Perangkat lunak | **Rp0** | Semua repositori di atas gratis diunduh |
| GPU | **[belum terverifikasi]** | Harga pasar sangat bervariasi; tidak ada sumber harga yang dapat diverifikasi per 3 Des 2026. Bandingkan dengan menyewa (8.3) sebelum membeli |
| Penyimpanan lokal | **[belum terverifikasi]** | Bobot model: Z-Image ~6 GB, FLUX.2 klein 4B ~8 GB, Wan 2.2 TI2V-5B ~34 GB (model card), LTX-2.5 puluhan GB. Siapkan disk 500 GB–2 TB |
| Cloud storage | **Rp0** s.d. 10 GB | Cloudflare R2 (perlu kartu) atau Backblaze B2 |
| Hosting UI | **Rp0** | HF Spaces static, Oracle Always Free (perlu kartu), atau localhost |

### 8.2 Biaya listrik (GPU lokal)

Tarif PLN Triwulan IV 2026: R-2/R-3 (3.500 VA ke atas) **Rp1.699,53/kWh**, belum termasuk PBJT daerah — [1](https://batarienergy.com/tarif-listrik), [3](https://www.metrotvnews.com/read/N4ECvmVv-daftar-lengkap-tarif-listrik-pln-november-2026-untuk-semua-golongan).

Asumsi (perkiraan saya, bukan pengukuran): PC + RTX 4090 menarik ~550 W saat beban penuh.

| Skenario | kWh | Biaya |
|---|---|---|
| 1 jam beban penuh | 0,55 | **Rp935** |
| 1 video 60 dtk (8 klip Wan 2.2 @ ~11 mnt + gambar + upscale ≈ 2 jam) | 1,1 | **~Rp1.900** |
| 100 video/bln | 110 | **~Rp187.000** |
| 300 video/bln | 330 | **~Rp561.000** |

### 8.3 Biaya GPU cloud (sewa per jam)

| GPU | RunPod Community | RunPod Secure | Vast.ai (median) | Dalam Rupiah (RunPod Community) |
|---|---|---|---|---|
| RTX 4090 24 GB | $0,34 | $0,69 | ~$0,47–0,55 | Rp6.257/jam |
| A100 80 GB PCIe | $1,19 | $1,39–1,79 | ~$0,84–0,89 | Rp21.900/jam |
| H100 PCIe | $1,99 | $2,89 | ~$1,73–2,20 | Rp36.622/jam |

Sumber: [1](https://www.spheron.network/blog/gpu-cloud-pricing-comparison-runpod-vs-vastai-2026/), [2](https://joulemath.com/blog/gpu-rental-prices-h100-h200-a100-rtx-4090-october-2026/), [3](https://dev.to/wayne_lay_957709c8ebac47a/what-does-a-cloud-gpu-cost-the-bill-behind-the-hourly-rate-1il5). Harga berubah tiap jam di pasar Vast.ai. Penyimpanan RunPod $0,10/GB/bln.

**Sewa vs beli:** pada Rp6.257/jam, 100 video/bln (200 jam) = Rp1,25 juta/bln. Listrik lokal Rp187.000/bln. Break-even pembelian GPU terjadi setelah beberapa bulan tergantung harga GPU — hitung dengan harga pasar saat Anda membeli.

### 8.4 Biaya API (jika dipakai)

| Layanan | Harga terverifikasi | Sumber |
|---|---|---|
| fal.ai FLUX.1 schnell | $0,003/MP (~Rp55/gambar) | [2](https://vibecoding.gallery/en/tools/fal-ai/) (5 Okt 2026) |
| fal.ai Nano Banana 2 | $0,08/gambar 1K (~Rp1.470) | Sama |
| fal.ai Seedream 5.0 Lite | $0,035/gambar (~Rp644) | Sama |
| fal.ai Wan 3 | $0,05–0,20/dtk (~Rp920–3.680/dtk) | Sama |
| fal.ai Kling 3.0 Pro | $0,112/dtk (~Rp2.060/dtk) | Sama |
| fal.ai Veo 3.1 | $0,20/dtk tanpa audio; $0,40/dtk dengan audio 1080p (~Rp7.360/dtk) | Sama |
| fal.ai LTX-2.3 | ~$0,077/klip (~Rp1.417) | [1](https://fal.ai/sandbox) |
| Gemini Flash | **Rp0** pada free tier | [2](https://klymentiev.com/blog/gemini-api-free-tier) |
| Groq | **Rp0** pada free tier | [1](https://console.groq.com/docs/rate-limits) |

### 8.5 Biaya operasional bulanan — tiga skenario

| Komponen | **A: Zero Budget** | **B: Hybrid Free** | **C: Best Quality** |
|---|---|---|---|
| LLM (skrip, scene) | Gemini free / Groq free / Ollama lokal | Sama | Gemini free + model berbayar untuk tugas sulit |
| Gambar | Pollinations Classic / Kaggle T4 | Lokal (Z-Image/klein) | Lokal + fal.ai untuk hero |
| Video | Kaggle T4 (30 jam/minggu) atau stock gratis | Wan 2.2 / LTX-2.5 lokal | Lokal + fal.ai (Wan 3/Veo/Kling) untuk 20% klip |
| TTS | Kokoro / Supertonic 3 / Piper | Sama + CosyVoice 3 untuk cloning | Sama + ElevenLabs untuk narator utama |
| Musik & SFX | ACE-Step; pustaka CC0 | Sama + Stable Audio Open | Sama + Suno/ElevenLabs |
| Subtitle | faster-whisper | Sama | Sama |
| Hosting | HF Spaces static / Oracle Free / localhost | Oracle Free + Cloudflare | VPS berbayar |
| Storage | Lokal / B2 10 GB | R2 10 GB | R2 berbayar |
| **Total/bulan** | **Rp0** | **Rp150.000–600.000** (listrik + internet + cadangan) | **Rp1–5 juta** (tergantung jumlah klip berbayar) |
| Biaya per video 60 dtk | Rp0 (waktu Anda) | ~Rp1.900 listrik | ~Rp100.000–500.000 jika 8 klip dari API |

**Contoh perhitungan Opsi C:** 8 klip Veo 3.1 dengan audio (8 dtk masing-masing) = 64 dtk × $0,40 = $25,60 ≈ **Rp471.000**. Dengan Wan 3 pada $0,10/dtk: $6,40 ≈ **Rp118.000**.

### 8.6 Batasan "gratis" yang harus dipahami

| Jenis | Contoh | Biaya tersembunyi |
|---|---|---|
| **Gratis sepenuhnya** | ComfyUI, HyperFrames, OpenCut, Kokoro, faster-whisper, MuseTalk, SeedVR2, RIFE, ACE-Step, Wan 2.2, Z-Image | Listrik, waktu setup, pemeliharaan |
| **Gratis jika pakai hardware sendiri** | Semua model lokal | GPU, listrik, pendinginan |
| **Gratis dengan batas kuota** | Gemini, Groq, Cloudflare, ZeroGPU, Kaggle, Google Flow | Kuota harian; bisa berubah tanpa pemberitahuan |
| **Gratis hanya non-komersial** | F5-TTS, Wav2Lip, MusicGen, MMAudio, AudioGen, MMS-TTS, FLUX.2 dev/klein 9B | Tidak boleh dipakai untuk produk berbayar |
| **Gratis dengan batas wilayah** | HunyuanVideo 1.5 (UE/Inggris/Korsel), MiniMax H3 (UE/Inggris/Korsel/AS) | Tidak boleh dipakai di wilayah tersebut |
| **Gratis dengan batas pendapatan** | LTX-2.5 (<$10 jt), Stable Audio Open (<$1 jt), FLUX 3 Klein (<$5 jt, belum terverifikasi) | Bayar lisensi di atas ambang |

---

## 9. Rekomendasi Kombinasi Teknologi

### Opsi A — Zero Budget (target Rp0)

**Untuk:** eksperimen, portofolio, validasi ide, penggunaan personal.

| Tahap | Teknologi | Alasan teknis |
|---|---|---|
| Orkestrasi | **OpenMontage** (AGPLv3) atau skrip Python sendiri + LangGraph | OpenMontage sudah punya pipeline lengkap dengan jalur nol API key |
| Teks (cerita, skrip, scene) | **Gemini free tier** → fallback **Groq** → fallback **Ollama** | Tidak butuh kartu kredit; Groq cepat untuk iterasi |
| Storyboard | LLM → JSON scene → gambar | Schema JSON memaksa output terstruktur |
| Gambar | **Pollinations Classic** (Rp0) atau Z-Image di **Kaggle T4** | Pollinations tanpa kunci; Kaggle untuk kualitas lebih baik |
| Video | Stock gratis (Pexels/Pixabay/Archive.org) + **Kaggle T4** untuk Wan 2.1 1.3B / FramePack | T4 16 GB cukup untuk model kecil |
| Suara | **Supertonic 3** (Indonesia, CPU) atau **Kokoro** (Inggris) atau **Piper** | Semua jalan di CPU, lisensi aman |
| Musik | **ACE-Step** (Kaggle) atau pustaka CC0 | — |
| SFX | Pustaka CC0 (Kenney, Freesound CC0) | Aman secara komersial |
| Subtitle | **faster-whisper** + FFmpeg | — |
| Komposisi | **HyperFrames** (Apache-2.0) atau FFmpeg | Hindari Remotion jika perusahaan >3 karyawan |
| Hosting | HF Spaces static / Oracle Always Free / localhost | — |

**Kekurangan:** kualitas video di bawah platform komersial; throughput sangat terbatas (Kaggle 30 jam/minggu); OpenMontage AGPLv3 membatasi penggunaan SaaS.

### Opsi B — Hybrid Free (kualitas terbaik dengan biaya minimal)

**Untuk:** kreator serius, agensi kecil, produk dengan margin tipis.

| Tahap | Teknologi | Alasan teknis |
|---|---|---|
| Orkestrasi | **ComfyUI** (API mode) + **LangGraph**/Celery; atau Activepieces (MIT) untuk low-code | ComfyUI adalah satu engine untuk semua model; API-nya stabil |
| Teks | Gemini free tier + Ollama (Qwen3) untuk tugas rutin | Kualitas tinggi tanpa biaya |
| Gambar | **Z-Image Turbo** (16 GB) + **FLUX.2 klein 4B** (edit, multi-ref) | Apache-2.0, cepat, konsistensi karakter |
| Video | **Wan 2.2 TI2V-5B** (24 GB) atau **LTX-2.5** (32 GB, audio sinkron) | Wan 2.2: lisensi paling bersih; LTX-2.5: satu pass untuk video+audio |
| Karakter | FLUX.2 klein 4B multi-referensi + LoRA untuk karakter utama | Konsistensi tanpa mengorbankan lisensi |
| Suara | **Supertonic 3** (Indonesia) + **CosyVoice 3** (cloning, 9 bahasa) | Kombinasi bahasa Indonesia + cloning legal |
| Musik/SFX | **ACE-Step** + **Stable Audio Open** + **HunyuanVideo-Foley** (sinkron video) | Foley dari video mengurangi kerja manual |
| Lip sync | **MuseTalk 1.5** (cepat) atau **LatentSync 1.6** (tajam, 18 GB) | Keduanya lisensi komersial |
| Upscale/interpolasi | **SeedVR2** + **RIFE** | Node inti ComfyUI, tanpa custom node |
| Subtitle | **WhisperX** (timestamp kata) + ASS + FFmpeg | Subtitle karaoke ala TikTok |
| Komposisi | **HyperFrames** + FFmpeg | Apache-2.0, render lokal tanpa watermark |
| Storage | Cloudflare R2 (10 GB gratis) | Egress gratis |
| UI | Next.js + FastAPI, atau **OpenCut**/**Concat** untuk editor | — |

**Kekurangan:** butuh GPU 24–32 GB; waktu render per video 1–3 jam; pemeliharaan model dan custom node.

### Opsi C — Best Quality (kualitas maksimal, bayar hanya jika perlu)

| Tahap | Teknologi | Alasan teknis |
|---|---|---|
| Orkestrasi | ComfyUI + LangGraph + antrean Redis/Celery | Skalabel; pekerja GPU terpisah dari API |
| Teks | Gemini free tier + model kelas atas untuk skrip utama | — |
| Gambar | **Qwen-Image-2512** (20B, FP8) untuk hero; Z-Image untuk bulk; **FLUX.2 klein 4B** untuk edit | Kualitas + lisensi bersih |
| Video | **Wan 2.2 A14B** (80 GB) atau **LTX-2.5** (32 GB) lokal untuk 80% klip; **fal.ai** (Veo 3.1/Kling 3.0/Wan 3) untuk 20% hero shot | Bayar hanya untuk klip yang menentukan kualitas |
| Karakter | LoRA training + Qwen-Image-Edit-2511 | Konsistensi tertinggi |
| Suara | CosyVoice 3 / Chatterbox (MIT, retired) + ElevenLabs (10 ribu karakter gratis) untuk narator utama | — |
| Musik | ACE-Step + Suno API untuk lagu utama | — |
| SFX | HunyuanVideo-Foley (sinkron) + Stable Audio Open | — |
| Lip sync | LatentSync 1.6 / InfiniteTalk / Wan-Animate-2 | Kualitas tertinggi yang terbuka |
| Upscale | SeedVR2 7B FP16 → 1080p/4K | — |
| Komposisi | HyperFrames + FFmpeg; render di GPU worker | — |
| Infra | GPU lokal 24–32 GB + burst ke RunPod/Vast.ai saat padat | Elastis |

**Kekurangan:** biaya Rp1–5 juta/bln; kompleksitas operasional tinggi.

---

## 10. Arsitektur Sistem yang Direkomendasikan

### 10.1 Diagram

```
┌─────────────────────────────────────────────────────────────────────────┐
│  FRONTEND (Next.js / React)  —  atau OpenCut / Concat / HyperFrames Studio│
│  Workspace: Ide → Skrip → Storyboard → Antrean Render → Timeline → Export │
└───────────────────────────────┬─────────────────────────────────────────┘
                                │ REST / WebSocket
┌───────────────────────────────▼─────────────────────────────────────────┐
│  API GATEWAY (FastAPI)  — auth, rate limit, validasi, webhook            │
└───────────────────────────────┬─────────────────────────────────────────┘
                                │
┌───────────────────────────────▼─────────────────────────────────────────┐
│  ORKESTRATOR (LangGraph)  — state machine per proyek, checkpoint JSON    │
│  Job queue: Redis + Celery (Python)  /  BullMQ (Node)                    │
└──┬──────────┬──────────┬──────────┬──────────┬──────────┬───────────────┘
   │          │          │          │          │          │
   ▼          ▼          ▼          ▼          ▼          ▼
┌──────┐  ┌──────┐  ┌──────┐  ┌──────┐  ┌──────┐  ┌──────────┐
│ LLM  │  │ TTS  │  │ IMG  │  │ VIDEO│  │ AUDIO│  │ LIPSYNC  │
│Gemini│  │Super │  │Z-Img │  │Wan2.2│  │ACE-  │  │MuseTalk /│
│ Groq │  │tonic3│  │klein │  │LTX2.5│  │Step  │  │LatentSync│
│Ollama│  │CosyV3│  │Qwen  │  │Hunyuan│ │Foley │  │InfiniteTk│
└──────┘  └──────┘  └──────┘  └──────┘  └──────┘  └──────────┘
   │          │          │          │          │          │
   └──────────┴──────────┴────┬─────┴──────────┴──────────┘
                              ▼
              ┌───────────────────────────────────┐
              │  GPU WORKER: ComfyUI (API :8188)  │
              │  + WanGP (low-VRAM)               │
              │  + SeedVR2 / RIFE (node inti)     │
              └───────────────┬───────────────────┘
                              ▼
              ┌───────────────────────────────────┐
              │  POST-PROCESS (CPU)               │
              │  WhisperX → ASS → FFmpeg libass   │
              │  HyperFrames (HTML→MP4) / MoviePy │
              │  loudnorm -14 LUFS, -1 dBTP       │
              └───────────────┬───────────────────┘
                              ▼
              ┌───────────────────────────────────┐
              │  STORAGE: PostgreSQL (metadata)   │
              │  MinIO / Cloudflare R2 (media)    │
              │  Output: 1080×1920 H.264, 9:16    │
              └───────────────────────────────────┘
```

### 10.2 Alur kerja otomatis (satu proyek)

1. **Ideasi** — input topik; LLM menghasilkan 2–3 konsep + estimasi biaya.
2. **Skrip** — LLM menulis naskah per scene dalam JSON:
   ```json
   {
     "title": "...",
     "scenes": [
       {
         "id": 1,
         "narration": "Teks yang dibacakan",
         "visual_prompt": "Deskripsi visual untuk model gambar",
         "camera": "close-up, slow push-in",
         "duration_s": 6,
         "sfx": "suara langkah",
         "character_ref": "char_01"
       }
     ]
   }
   ```
3. **Storyboard** — untuk setiap scene, hasilkan gambar dengan Z-Image/FLUX.2 klein menggunakan referensi karakter; tampilkan contact sheet; **tunggu persetujuan pengguna**.
4. **Animasi** — untuk setiap gambar yang disetujui, jalankan I2V (Wan 2.2 TI2V-5B / LTX-2.5). Klip 5–8 detik.
5. **Suara** — TTS per scene (Supertonic 3/Kokoro/CosyVoice 3); hitung durasi audio sebenarnya; sesuaikan durasi klip.
6. **Musik & SFX** — ACE-Step untuk musik latar; HunyuanVideo-Foley atau Stable Audio Open untuk SFX; ducking musik 15–20 dB di bawah suara.
7. **Lip sync** (bila ada dialog) — MuseTalk 1.5 atau LatentSync 1.6.
8. **Upscale & interpolasi** — SeedVR2 ke 1080p; RIFE 24→48 fps bila perlu.
9. **Subtitle** — WhisperX pada audio narasi → timestamp kata → file ASS → burn-in.
10. **Komposisi** — HyperFrames/FFmpeg: susun klip, transisi, teks, audio; normalisasi loudness ke −14 LUFS.
11. **Export** — 1080×1920 (9:16), H.264, AAC; simpan ke R2; kirim webhook ke frontend.

### 10.3 Komponen dan alasannya

| Komponen | Pilihan | Alasan |
|---|---|---|
| Engine model | ComfyUI (API) | Satu engine untuk gambar, video, audio; graph JSON bisa disimpan sebagai template; endpoint `/prompt`, `/history`, `/view` sudah stabil [2](https://use-apify.com/blog/comfyui-n8n-image-generation) |
| Low-VRAM fallback | WanGP | Menjalankan HunyuanVideo 1.5 di 6 GB |
| Orkestrator | LangGraph | State machine dengan checkpoint; proyek bisa dilanjutkan setelah gagal |
| Antrean | Redis + Celery / BullMQ | Render video butuh menit sampai jam; jangan blokir request HTTP |
| Editor | OpenCut atau Concat | Keduanya open-source; Concat punya MCP server untuk agent |
| Komposisi | HyperFrames (Apache-2.0) | Render lokal tanpa watermark, tanpa biaya per render; Remotion butuh lisensi perusahaan |
| Database | PostgreSQL | Metadata proyek, scene, job, biaya |
| Object storage | MinIO (lokal) / Cloudflare R2 | Egress gratis untuk R2 |
| Observabilitas | Prometheus + Grafana (opsional) | Melacak waktu render per model |

### 10.4 Kepatuhan lisensi dalam sistem

- Simpan **lisensi setiap model** di tabel database dan tampilkan di UI (seperti VoiceStudio dan OpenMontage lakukan).
- **Gate persetujuan** sebelum memanggil API berbayar (OpenMontage punya `spend caps` dan `per-action approval thresholds`).
- **Watermark/label** untuk audio sintetis dan video AI.
- **Log persetujuan** voice cloning: siapa pemilik suara, kapan, untuk tujuan apa.
- **Pemeriksaan wilayah**: jika pengguna dari UE/Inggris/Korsel/AS, blokir HunyuanVideo 1.5 dan MiniMax H3.
- **AGPL**: jika memodifikasi OpenMontage dan menyajikannya sebagai layanan jaringan, Anda wajib membuka kode.

### 10.5 Opsi deployment

| Opsi | Komponen | Biaya |
|---|---|---|
| **Lokal** | Semua di satu PC dengan GPU | Listrik |
| **Hybrid** | UI + API di Oracle Always Free / HF Spaces; GPU worker di rumah | Rp0 + listrik |
| **Cloud elastis** | API di VPS; GPU worker di RunPod/Vast.ai sesuai kebutuhan | Rp6.000–37.000/jam GPU |

---

## 11. Daftar Link dan Dokumentasi

### 11.1 Sumber primer (diverifikasi langsung)

**Platform & orkestrasi**
- ComfyUI: https://github.com/Comfy-Org/ComfyUI · https://docs.comfy.org
- ComfyUI Manager: https://github.com/Comfy-Org/ComfyUI-Manager
- OpenMontage: https://github.com/OpenMontageInc/OpenMontage · https://openmontage.video
- HyperFrames: https://github.com/heygen-com/hyperframes · https://hyperframes.heygen.com · https://hyperframes.heygen.com/faq
- WanGP: https://github.com/deepbeepmeep/WanGP
- Open Generative AI: https://github.com/Anil-matcha/Open-Generative-AI
- OpenShorts: https://github.com/mutonby/openshorts
- MoneyPrinterTurbo: https://github.com/harry0703/MoneyPrinterTurbo
- Pixelle-Video: https://github.com/ATH-MaaS/Pixelle-Video
- AI-Youtube-Shorts-Generator: https://github.com/Anil-matcha/AI-Youtube-Shorts-Generator
- ShortGPT: https://github.com/RayVentura/ShortGPT
- MoneyPrinterV2: https://github.com/FujiwaraChoki/MoneyPrinterV2
- VoiceStudio: https://github.com/debpalash/VoiceStudio · https://voicestudio.sh
- OpenCut: https://github.com/opencut-app/OpenCut · https://opencut.app
- OpenCut-AI: https://github.com/Ekaanth/OpenCut-AI
- Concat: https://github.com/jub0t/Concat
- MakeMyClip/editor: https://github.com/MakeMyClip/editor
- n8n: https://github.com/n8n-io/n8n · Activepieces: https://github.com/activepieces/activepieces
- LangGraph: https://github.com/langchain-ai/langgraph · Ollama: https://github.com/ollama/ollama

**Model video**
- Wan 2.2: https://github.com/Wan-Video/Wan2.2 · https://huggingface.co/Wan-AI/Wan2.2-TI2V-5B
- Wan 2.1: https://github.com/Wan-Video/Wan2.1
- Wan-Animate-2: https://github.com/Wan-Video/Wan-Animate-2
- HunyuanVideo 1.5: https://github.com/Tencent-Hunyuan/HunyuanVideo-1.5
- LTX-2.5: https://github.com/Lightricks/LTX-2 · https://ltx.io/model/ltx-2-5 · https://docs.ltx.io/models/ltx-2-5
- Kandinsky 6.0 Video: https://github.com/kandinskylab/kandinsky-6 · https://arxiv.org/abs/2610.05608
- LongCat-Video: https://github.com/meituan-longcat/LongCat-Video
- MiniMax H3: https://huggingface.co/MiniMaxAI/MiniMax-H3 · https://huggingface.co/MiniMaxAI/MiniMax-H3/raw/main/LICENSE
- MAGI-2-preview: https://github.com/SandAI-org/MAGI-2-preview
- LingBot-Video: https://github.com/Robbyant/lingbot-video
- CogVideoX: https://github.com/zai-org/CogVideo · Mochi: https://github.com/genmoai/mochi
- VACE: https://github.com/ali-vilab/VACE · FramePack: https://github.com/lllyasviel/FramePack

**Model gambar**
- Z-Image: https://github.com/Tongyi-MAI/Z-Image
- FLUX.2: https://github.com/black-forest-labs/flux2 · https://huggingface.co/black-forest-labs/FLUX.2-klein-4B
- Qwen-Image: https://github.com/QwenLM/Qwen-Image
- stable-diffusion.cpp: https://github.com/leejet/stable-diffusion.cpp
- DiffSynth-Studio: https://github.com/modelscope/DiffSynth-Studio

**Audio**
- Whisper: https://github.com/openai/whisper · faster-whisper: https://github.com/SYSTRAN/faster-whisper · whisper.cpp: https://github.com/ggml-org/whisper.cpp · WhisperX: https://github.com/m-bain/whisperX
- Kokoro: https://github.com/hexgrad/kokoro · https://huggingface.co/hexgrad/Kokoro-82M
- Supertonic 3: https://huggingface.co/supertone/supertonic-3 · https://github.com/supertone-oss-archive/supertonic
- Piper: https://github.com/OHF-Voice/piper1-gpl
- CosyVoice: https://github.com/QwenAudio/CosyVoice
- Chatterbox: https://github.com/resemble-ai/chatterbox
- OpenVoice: https://github.com/myshell-ai/OpenVoice · MeloTTS: https://github.com/myshell-ai/MeloTTS
- ACE-Step: https://github.com/ACE-Music/ACE-Step · DiffRhythm: https://github.com/ASLP-lab/DiffRhythm
- Stable Audio: https://github.com/Stability-AI/stable-audio-tools
- HunyuanVideo-Foley: https://github.com/Tencent-Hunyuan/HunyuanVideo-Foley
- MMAudio: https://github.com/hkchengrex/MMAudio
- Benchmark TTS Indonesia: https://github.com/rmaw22/tts-id-bench

**Lip sync, upscale, interpolasi**
- MuseTalk: https://github.com/TMElyralab/MuseTalk · LatentSync: https://github.com/bytedance/LatentSync
- InfiniteTalk: https://github.com/MeiGen-AI/InfiniteTalk · LivePortrait: https://github.com/KlingAIResearch/LivePortrait
- SeedVR2: https://github.com/ByteDance-Seed/SeedVR · FlashVSR: https://github.com/OpenImagingLab/FlashVSR
- RIFE: https://github.com/hzwer/Practical-RIFE · Real-ESRGAN: https://github.com/xinntao/Real-ESRGAN

**Dokumentasi API gratis**
- Gemini rate limits: https://ai.google.dev/gemini-api/docs/rate-limits
- Groq rate limits: https://console.groq.com/docs/rate-limits
- Cloudflare Workers AI pricing: https://developers.cloudflare.com/workers-ai/platform/pricing/
- HF ZeroGPU: https://huggingface.co/docs/hub/en/spaces-zerogpu
- HF Inference Providers pricing: https://huggingface.co/docs/inference-providers/pricing
- HF Spaces: https://huggingface.co/docs/hub/en/spaces-overview · https://huggingface.co/docs/hub/en/spaces-gpus
- fal.ai Sandbox: https://fal.ai/sandbox
- Pollinations API: https://github.com/pollinations/pollinations/blob/master/APIDOCS.md

### 11.2 Sumber sekunder (dipakai untuk klaim yang ditandai)

**Viblo AI** — [1](https://viblo.ai/pricing/) [2](https://techpilot.ai/tools/viblo/) [3](https://app.viblo.ai/price-page) [4](https://taletok.io/blog/viblo-ai-alternatives/) [5](https://toolso.ai/tool/viblo)

**Model video** — [1](https://www.cinemadrop.com/blog/open-source-ai-video-generator) [2](https://vdf.ai/blog/best-local-video-generation-models/) [3](https://arxiv.org/abs/2610.05608) [4](https://arxiv.org/pdf/2610.05608) [5](https://mmlong818.github.io/ai-pulse/articles/sand-ai-magi-2-preview-open-weights.html) · [1](https://computingforgeeks.com/run-wan-video-generation-locally/) [2](https://huggingface.co/Wan-AI/Wan2.2-TI2V-5B) [3](https://intelligibberish.com/articles/best-local-video-generation-models-by-vram/) · [1](https://atoms.dev/blog/minimax-h3-open-weights-multimodal-video-model) [2](https://design.minimax.io/h3) [3](https://huggingface.co/MiniMaxAI/MiniMax-H3/raw/main/LICENSE) · [1](https://ltx.io/model/capabilities/ai-video-generator) [3](https://wavespeed.ai/blog/posts/best-free-ai-video-generators-2026/) [5](https://overchat.ai/ai-hub/best-free-ai-video-generators)

**Model gambar & karakter** — [1](https://www.thundercompute.com/blog/best-open-source-image-generation-models) [2](https://invideo.io/blog/open-source-image-models-licenses/) [3](https://devtoollab.com/blog/open-source-ai-image-generators-self-host) [4](https://builderai.tools/blog/best-open-source-image-generation-stack-2026) [5](https://axiomi.si/guides/best-local-llm-for-image-generation) · [1](https://iimagined.ai/blog/consistent-character-without-lora) [2](https://github.com/iFayens/ComfyUI-PuLID-Flux2) [3](https://builderai.tools/blog/ai-image-editing-flux-kontext-qwen-image-edit-step1x) [5](https://iimagined.ai/blog/pulid-flux)

**TTS & voice** — [1](https://www.aivoicebase.com/blog/best-open-source-text-to-speech-models) [2](https://voicemodeler.com/guides/open-source-text-to-speech) [3](https://ltx.io/blog/best-open-source-text-to-speech-models) [4](https://www.femaleswitch.com/directories/tpost/open-source-voice-cloning-tools) [5](https://builderai.tools/blog/open-weight-text-to-speech-models-2026) · [1](https://huggingface.co/facebook/mms-tts-ind) [2](https://github.com/jub0t/Concat/pull/383) [3](https://github.com/rmaw22/tts-id-bench) · [1](https://huggingface.co/supertone/supertonic-3) [2](https://supertonic3.github.io/) [3](https://supertone-inc.github.io/supertonic-py/) · [1](https://edge-tts.com/terms/) [2](https://freeapihub.com/blog/best-free-text-to-speech-apis) [3](https://www.assemblyai.com/blog/free-open-source-text-to-speech)

**Musik & SFX** — [1](https://boppy.me/blog/best-open-source-ai-music-models) [2](https://www.spheron.network/blog/deploy-open-source-ai-music-generation-gpu-cloud-2026/) [3](https://localai.co.kr/en/guides/local-music-model-comparison) [4](https://songcreator.pro/blog/best-gpu-for-ai-music-generation) [5](https://www.datacamp.com/blog/top-open-source-ai-audio-models) · [1](https://github.com/Tencent-Hunyuan/HunyuanVideo-Foley) [2](https://www.aipotluck.org/product/mmaudio) [3](https://www.soundverse.ai/blog/article/best-ai-sound-effects-generators-2027) [4](https://github.com/Gharib89/skills/issues/655) [5](https://builderai.tools/tool/audioldm-1)

**Lip sync & upscale** — [1](https://tomodahinata.com/en/blog/ai-lip-sync-talking-head-model-selection-guide-2026) [2](https://github.com/TMElyralab/MuseTalk) [3](https://nexgpu.net/en/models/wav2lip/) [4](https://huggingface.co/TMElyralab/MuseTalk) [5](https://github.com/tmac1973/llama-toolchest/issues/695) · [1](https://www.videoproc.com/video-editor/open-source-video-upscaler.htm) [2](https://artokun.mintlify.app/blog/video-upscale-comfyui) [3](https://github.com/ousiassllc/mam/issues/1031) [4](https://huggingface.co/numz/SeedVR2_comfyUI) [5](https://seedvr2.net/zh/blog/tutorials/seedvr2-top-free-upscaler-2026)

**Free tier & biaya** — [1](https://huggingface.co/docs/hub/en/spaces-zerogpu) [2](https://nexodatech.com/veo-3-1-free-tier-video-limits/) [3](https://inferencehub.org/blog/free-ai-credits-that-reset-2026) [4](https://wavespeed.ai/blog/posts/best-free-ai-video-generators-2026/) [5](https://www.datacamp.com/blog/free-ai-tools) · [1](https://ai.google.dev/gemini-api/docs/rate-limits) [2](https://klymentiev.com/blog/gemini-api-free-tier) [3](https://apidog.com/blog/gemini-api-free-tier/) · [1](https://console.groq.com/docs/rate-limits) [2](https://creditforstartups.com/resources/groq-api-key) [3](https://swapbiswas.com/blog/groq-api-key/) · [1](https://developers.cloudflare.com/workers-ai/platform/pricing/) [2](https://dev.to/sungwoo_lee_e0f26be4a29fd/cloudflare-workers-ai-10000-free-neurons-a-day-then-0011-4d93) [3](https://mvalentsev.github.io/awesome-free-ai-coding/providers/cloudflare-workers-ai/) · [1](https://fal.ai/sandbox) [2](https://vibecoding.gallery/en/tools/fal-ai/) [3](https://myclaw.ai/blog/minimax-h3-free-online) · [1](https://huggingface.co/docs/inference-providers/pricing) [2](https://freellmapi.co/free-huggingface-inference-api) [3](https://github.com/robhunter/agentdeals/issues/2732) · [1](https://agentdeals.dev/vendor/pollinations-ai) [2](https://github.com/pollinations/pollinations/blob/master/APIDOCS.md) [3](https://ai.miraheze.org/wiki/Pollinations) · [1](https://fastero.com/blog/kaggle-vs-colab) [2](https://fastero.com/blog/kaggle-notebooks) [3](https://nandigamharikrishna.substack.com/p/kaggles-free-gpus-for-ai-experiments) · [1](https://nubbo.app/articles/cloudflare-r2-free-tier/) [2](https://www.marktechpost.com/2026/12/02/cheaper-aws-alternatives/) [3](https://billiem.uk/posts/free-compute-july-2026/)

**Biaya listrik, kurs, GPU** — [1](https://batarienergy.com/tarif-listrik) [2](https://journalarta.com/news/2026/12/03/tarif-listrik-pln-desember-2026-3/) [3](https://www.metrotvnews.com/read/N4ECvmVv-daftar-lengkap-tarif-listrik-pln-november-2026-untuk-semua-golongan) · [1](https://journalarta.com/news/2026/12/03/kurs-dollar-ke-rupiah-hari-ini-03-12-2026/) [2](https://www.bi.go.id/id/statistik/informasi-kurs/jisdor/default.aspx) [3](https://portalmadura.com/harga-rupiah-hari-ini-bergerak-di-rp18-429-per-dolar-as-cek-kurs-bca-hingga-bri-348740) · [1](https://www.spheron.network/blog/gpu-cloud-pricing-comparison-runpod-vs-vastai-2026/) [2](https://joulemath.com/blog/gpu-rental-prices-h100-h200-a100-rtx-4090-october-2026/) [3](https://dev.to/wayne_lay_957709c8ebac47a/what-does-a-cloud-gpu-cost-the-bill-behind-the-hourly-rate-1il5)

**Otomasi & editor** — [1](https://github.com/AdityaDugar11/AI-Content-Generation-Automation-Pipeline-n8n-ComfyUI) [2](https://use-apify.com/blog/comfyui-n8n-image-generation) [3](https://www.sygnal.com/kb/exposing-comfyui-as-an-external-api) [4](https://www.trezalabs.com/blog/best-ai-video-pipeline-apps) [5](https://blog.comfy.org/p/comfy-api-is-live-deploy-comfyui) · [1](https://dev.to/reelmint/open-source-ai-shorts-generators-the-repos-worth-running-in-2026-2kcp) [5](https://riffkit.ai/blog/moneyprinterturbo-alternative) · [1](https://github.com/jub0t/concat) [2](https://github.com/MakeMyClip/editor) [3](https://github.com/MikyJ05/OpenCut-AI) [4](https://github.com/opencut-app/opencut) [5](https://ai.plainenglish.io/how-to-build-your-own-free-open-source-ai-video-editor-aeacbd319d20) · [1](https://hyperframes.heygen.com/) [2](https://hyperframes.heygen.com/faq) [3](https://hyperframes.heygen.com/blog/best-open-source-ai-video-editors)

---

## 12. Kesimpulan dan Prioritas Implementasi

### 12.1 Kesimpulan

1. **Viblo AI tidak punya free tier.** Alternatif gratis yang paling dekat secara fungsi adalah kombinasi **OpenMontage + ComfyUI + model lokal**.
2. **Kualitas video generatif open-source sudah layak produksi** untuk format pendek: Wan 2.2 (Apache-2.0), Kandinsky 6.0 Video (MIT), dan LTX-2.5 (audio sinkron) adalah tiga pilihan utama. Semuanya butuh GPU 24–32 GB.
3. **Yang paling mudah diganti dengan open-source** (dan hasilnya sudah matang): TTS, subtitle, upscaling, interpolasi, musik, editing, komposisi.
4. **Yang paling sulit**: video generatif kualitas tinggi, avatar presenter, dan voice cloning yang etis.
5. **Biaya Rp0 tercapai** dengan GPU sendiri (listrik ~Rp1.900/video) atau Kaggle (30 jam/minggu). API gratis tanpa kartu kredit tersedia untuk teks, TTS, dan STT.

### 12.2 Prioritas implementasi (roadmap)

**Fase 1 — MVP teks-ke-video (2–4 minggu, Rp0)**
- Pasang ComfyUI + model gambar (Z-Image Turbo) + TTS (Supertonic 3/Kokoro) + faster-whisper + FFmpeg.
- Bangun skrip Python: Gemini free tier → JSON scene → gambar → TTS → subtitle → komposisi FFmpeg (gambar dengan efek Ken Burns).
- Output: video 9:16 1080×1920 dengan narasi, subtitle, dan musik.
- **Hasil:** pengganti fungsi "script-based shorts" Viblo, tanpa video generatif.

**Fase 2 — Video generatif (4–8 minggu, butuh GPU 24 GB atau Kaggle)**
- Tambahkan Wan 2.2 TI2V-5B (I2V dari gambar storyboard).
- Tambahkan ACE-Step untuk musik dan pustaka CC0 untuk SFX.
- Tambahkan SeedVR2 + RIFE untuk upscale dan interpolasi.
- **Hasil:** pipeline lengkap 20 kemampuan kecuali lip sync dan voice cloning.

**Fase 3 — Karakter & dialog (8–12 minggu)**
- FLUX.2 klein 4B multi-referensi + LoRA untuk konsistensi karakter.
- MuseTalk 1.5 atau LatentSync 1.6 untuk lip sync.
- CosyVoice 3 untuk voice cloning dengan alur persetujuan.
- **Hasil:** cerita dengan karakter konsisten yang berbicara.

**Fase 4 — Produk (12+ minggu)**
- Frontend workspace (Next.js) + API (FastAPI) + antrean (Redis/Celery) + ComfyUI worker.
- Editor: integrasi OpenCut atau Concat.
- Komposisi: HyperFrames.
- Kepatuhan lisensi: tabel lisensi model, gate persetujuan biaya, watermark, pemeriksaan wilayah.
- **Hasil:** platform SaaS setara Viblo. Perhatikan AGPL OpenMontage dan lisensi WanGP jika menjual layanan.

### 12.3 Risiko dan mitigasi

| Risiko | Dampak | Mitigasi |
|---|---|---|
| Kuota free tier berubah | Pipeline berhenti | Jalankan model lokal sebagai fallback; abstraksikan provider |
| Model di-retire (Chatterbox, Supertonic) | Harus migrasi | Pilih model dengan lisensi permisif dan komunitas besar; simpan bobot |
| Lisensi model berubah | Produk melanggar | Catat lisensi per versi bobot; hindari model non-komersial |
| Pembatasan wilayah (Hunyuan, MiniMax H3) | Tidak bisa dipakai di UE/Inggris/Korsel/AS | Gunakan Wan 2.2/Kandinsky sebagai default global |
| GPU tidak cukup | Render gagal | WanGP untuk low-VRAM; Kaggle/RunPod untuk burst |
| Edge TTS tidak resmi | Bisa diblokir kapan saja | Jangan pakai untuk produk komersial; gunakan Kokoro/Supertonic/Piper |
| Voice cloning disalahgunakan | Masalah hukum & reputasi | Persetujuan tertulis, watermark, log audit |

### 12.4 Daftar item yang belum terverifikasi

- Lisensi dan VRAM FLUX 3 Image Klein (hanya ditemukan di blog).
- Lokasi repo LTX Desktop.
- Repo YuE dan lisensi YuE2.
- Kredit gratis Replicate.
- Apakah Google Cloud TTS memerlukan kartu kredit untuk free tier.
- Lisensi dataset suara Piper `id_ID-news_tts-medium`.
- Lisensi bobot LatentSync 1.6.
- Lisensi bobot ZONOS3-Mini di Hugging Face.
- Repo Agnes-Video-2.0-MoE.
- Lokasi repo StoryDiffusion.
- MCP server WanGP.
- Detail Pixelle-Video (API, hardware, kualitas).
- Kecepatan T4 dibanding RTX 4090 untuk beban difusi.
- Harga beli GPU.
