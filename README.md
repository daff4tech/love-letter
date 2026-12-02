# For Adee Luna

Website surat digital personal dari **kakaa daffa** untuk **Adee Luna**.

> A little place, made just for you.

Dibangun dengan Next.js (App Router), JavaScript, Tailwind CSS, Framer Motion,
dan Lucide Icons. Seluruh antarmuka berbahasa Indonesia. Tidak memakai layanan
atau API berbayar.

**Production:** https://for-adee-luna.vercel.app

Repository: https://github.com/daff4tech/love-letter

## Isi website

1. **Private Access** — selalu menjadi halaman pertama setiap kali website
   dibuka/di-refresh. Verifikasi password dilakukan server-side dengan session
   cookie HttpOnly/Secure/SameSite dan pembatasan percobaan. Ada satu foto
   kenangan di bawahnya.
2. **Find the Missing Star** — mini game konstelasi satu level yang ringan dan
   nyaman dimainkan lewat sentuhan; foto muncul setelah bintang ditemukan.
3. **The Letter** — cukup tekan amplopnya untuk membuka surat tanpa tombol
   terpisah (dengan foto), lalu surat ivory dengan efek typing halus, foto
   selingan di tengah surat, dan tombol untuk langsung menampilkan seluruh teks.
4. **Final Screen** — penutup minimalis dan tombol kembali ke awal.

Musik **Shape of My Heart** disertakan dari file Google Drive pemilik project
dan langsung dimulai dari **detik ke-40**. Volume naik perlahan selama ±3 detik
saat musik mulai agar tidak mendadak kencang, dan turun sebentar saat dijeda.
Player mencoba autoplay saat halaman dibuka; karena batasan browser HP, musik
baru bersuara setelah pengguna menekan tombol "Buka" atau sentuhan pertama.
Tombol Play/Pause dan Mute selalu tersedia. Foto disebar ke beberapa
halaman (gerbang, game, amplop, sela surat, penutup) dan memakai placeholder
elegan jika aset belum tersedia. Halaman panjang selalu dapat digulir; tidak
ada pengunci scroll atau transisi yang membuat layar kosong.

## Struktur folder

```txt
app/
  api/unlock/route.js     Verifikasi password + membuat session cookie
  api/session/route.js    Cek sesi & menghapus sesi
  globals.css             Design tokens, tipografi, amplop, surat, bintang
  layout.js               Font lokal + metadata
  page.js                 Orkestrasi tahapan website
components/
  PasswordGate.js
  StarGame.js
  Envelope.js
  Letter.js
  PhotoGallery.js
  MusicPlayer.js
  FinalScreen.js
  Starfield.js
  ui.js
hooks/
  usePrefersReducedMotion.js
lib/
  auth.js                 Hash scrypt, HMAC session, rate limit
  config.js               Nama, tanggal, musik, dan daftar foto
  letter.js               Data surat (dipisah dari tampilan)
scripts/
  hash-password.mjs       Membuat hash password untuk env
public/
  photos/                 Foto pribadi
  audio/                  File musik resmi (opsional)
```

## Menjalankan secara lokal

Prasyarat: Node.js 20+ dan npm.

```bash
npm install
cp .env.example .env.local
node scripts/hash-password.mjs 0509
```

Salin hasil hash ke `ACCESS_PASSWORD_HASH` di `.env.local`, lalu isi
`SESSION_SECRET` dengan nilai acak, contoh:

```bash
openssl rand -base64 32
```

Jalankan:

```bash
npm run dev
```

Buka `http://localhost:3000`.

## Environment variable

| Nama | Wajib | Keterangan |
| --- | --- | --- |
| `ACCESS_PASSWORD_HASH` | Disarankan | Hash scrypt dari password akses. |
| `ACCESS_PASSWORD` | Alternatif | Password polos yang hanya dibaca server. |
| `SESSION_SECRET` | Ya (production) | Kunci HMAC untuk menandatangani session. |
| `NEXT_PUBLIC_MUSIC_URL` | Tidak | URL audio resmi bila tidak memakai file lokal. |

`ACCESS_PASSWORD_HASH` diprioritaskan. Jangan pernah commit file `.env`.

## Mengganti isi dan aset

- **Teks surat**: `lib/letter.js`. Pertahankan gaya bahasa asli.
- **Nama, tagline, tanggal, daftar foto**: `lib/config.js`.
- **Foto**: ganti file di `public/photos/` lalu atur `photos.gate`,
  `photos.game`, `photos.envelope`, `photos.letter`, `photos.letterGallery`,
  dan `photos.final` di `lib/config.js`.
- **Musik**: ganti `public/audio/shape-of-my-heart.mp3` dengan file resmi,
  atau isi `NEXT_PUBLIC_MUSIC_URL` dengan URL audio HTTPS. Ubah detik awal
  lewat `musicStartSeconds`, serta halus tidaknya transisi lewat
  `musicFadeInSeconds`, `musicFadeOutSeconds`, dan `musicVolume` di
  `lib/config.js`.
- **Password**: buat hash baru dengan `node scripts/hash-password.mjs <password>`.

## Keamanan autentikasi

- Password tidak disimpan di kode frontend dan tidak ditaruh di localStorage.
- Verifikasi dilakukan di API server-side memakai `crypto.scrypt` dan
  perbandingan timing-safe.
- Session berupa token bertanda tangan HMAC-SHA256 dengan masa berlaku 12 jam.
- Cookie memakai `HttpOnly`, `Secure` di production, dan `SameSite=Lax`.
- Maksimal 5 percobaan gagal per 15 menit per IP, lalu diblokir sementara.
- Respons API tidak pernah membocorkan password atau hash.

Catatan: rate limit berbasis memori bersifat best-effort di environment
serverless. Untuk kebutuhan lebih ketat, gunakan penyimpan bersama.

## Deployment ke Vercel

1. Push repository ke GitHub.
2. Di Vercel, pilih **Add New Project** lalu impor repository ini.
3. Framework preset: **Next.js** (terdeteksi otomatis).
4. Tambahkan environment variable:
   - `ACCESS_PASSWORD_HASH`
   - `SESSION_SECRET`
   - `NEXT_PUBLIC_MUSIC_URL` (opsional)
5. Deploy. Setelah itu buka domain Vercel dan uji seluruh alur.

`vercel.json` dan `next.config.mjs` sudah disiapkan dengan region Singapura
(`sin1`), header keamanan, dan cache foto.

## Pengujian yang sudah dilakukan

- `npm run build` sukses tanpa error.
- `npm run lint` bersih.
- API password salah mengembalikan 401 + pesan yang ditentukan.
- API password benar mengembalikan 200 + cookie HttpOnly/Secure/SameSite.
- API session menolak token kosong/tidak valid dan menerima token sah.
- Rate limit memicu 429 setelah 5 percobaan gagal.
- Uji komponen (jsdom): gerbang password, mini game, amplop, typing surat,
  seluruh isi surat, galeri foto, final screen, kontrol musik, dan mode
  `prefers-reduced-motion`.

Catatan pengujian: Chromium/Playwright tidak dapat diunduh di sandbox ini,
sehingga pengujian interaksi dilakukan melalui jsdom terhadap komponen React
produksi, bukan screenshot browser. Untuk pemeriksaan visual menyeluruh,
buka website di smartphone setelah deployment.
