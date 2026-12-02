// Konfigurasi utama website — ubah di sini tanpa menyentuh komponen.
export const siteConfig = {
  title: "For Adee Luna",
  tagline: "A little place, made just for you.",
  gateTitle: "A little place for you",
  recipient: "Adee Luna",
  sender: "kakaa daffa",
  specialDate: "5 September",
  specialDateNote: "hari pertama kita dekat.",
  musicSrc: process.env.NEXT_PUBLIC_MUSIC_URL || "/audio/shape-of-my-heart.mp3",
  musicTitle: "Shape of My Heart",
  photos: [
    {
      src: "/photos/foto-1.jpg",
      alt: "Foto kenangan pertama",
      caption: "salah satu hari yang aku suka.",
    },
    {
      src: "/photos/foto-2.jpg",
      alt: "Foto kenangan kedua",
      caption: "kamu, di salah satu momen favoritku.",
    },
    {
      src: "/photos/foto-3.jpg",
      alt: "Foto kenangan ketiga",
      caption: "dan masih banyak yang ingin kita lewati.",
    },
  ],
};

export const authConfig = {
  cookieName: "for-adee-session",
  sessionDurationSeconds: 60 * 60 * 12, // 12 jam
  maxFailedAttempts: 5,
  attemptWindowMs: 15 * 60 * 1000,
  blockDurationMs: 15 * 60 * 1000,
};