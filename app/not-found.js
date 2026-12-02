import Link from "next/link";

export default function NotFound() {
  return (
    <main className="flex min-h-[100dvh] flex-col items-center justify-center sky-glow px-6 text-center">
      <p className="font-mono-accent text-[10px] uppercase tracking-[0.3em] text-champagne">
        404
      </p>
      <h1 className="font-display mt-4 text-3xl text-ivory">
        Halamannya tidak ada.
      </h1>
      <p className="font-letter mt-3 text-xl italic text-[rgba(245,240,232,0.72)]">
        mungkin memang cuma ada satu jalan menuju suratnya.
      </p>
      <Link href="/" className="btn-ghost mt-8">
        kembali
      </Link>
    </main>
  );
}