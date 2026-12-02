// Konfigurasi utama website — ubah di sini tanpa menyentuh komponen.
export const siteConfig = {
  title: "For Adee Luna",
  tagline: "A little place, made just for you.",
  gateTitle: "A little place for you",
  recipient: "Adee Luna",
  sender: "kakaa daffa",
  specialDate: "5 September",
  specialDateNote: "hari pertama kita dekat.",
  musicSrc:
    process.env.NEXT_PUBLIC_MUSIC_URL || "/audio/shape-of-my-heart.mp3",
  musicTitle: "Shape of My Heart",
  // Lagu dimulai dari detik ke-40 saat pertama diputar.
  musicStartSeconds: 40,
  // Volume naik perlahan saat musik mulai agar tidak mendadak kencang.
  musicVolume: 1,
  musicFadeInSeconds: 3.2,
  musicFadeOutSeconds: 0.35,
};

// Foto disebar ke beberapa halaman agar tidak menumpuk di satu tempat.
export const photos = {
  gate: {
    src: "/photos/foto-1.jpg",
    alt: "Foto kenangan pertama",
    caption: "kamu, di salah satu hari favoritku.",
  },
  game: {
    src: "/photos/foto-2.jpg",
    alt: "Foto kenangan kedua",
    caption: "satu momen kecil yang aku simpan baik-baik.",
  },
  envelope: {
    src: "/photos/foto-3.jpg",
    alt: "Foto kenangan ketiga",
    caption: "dan masih banyak yang ingin kita lewati.",
  },
  letter: [
    {
      src: "/photos/foto-1.jpg",
      alt: "Foto kenangan pertama",
      caption: "hari yang sederhana, tapi berarti.",
    },
    {
      src: "/photos/foto-3.jpg",
      alt: "Foto kenangan ketiga",
      caption: "kamu, di salah satu momen favoritku.",
    },
  ],
  letterGallery: [
    {
      src: "/photos/foto-2.jpg",
      alt: "Foto kenangan kedua",
      caption: "satu lagi yang selalu bikin aku senyum.",
    },
  ],
  final: {
    src: "/photos/foto-2.jpg",
    alt: "Foto kenangan kedua",
    caption: "terima kasih sudah sampai di sini.",
  },
};

export const authConfig = {
  cookieName: "for-adee-session",
  sessionDurationSeconds: 60 * 60 * 12, // 12 jam
  maxFailedAttempts: 5,
  attemptWindowMs: 15 * 60 * 1000,
  blockDurationMs: 15 * 60 * 1000,
};