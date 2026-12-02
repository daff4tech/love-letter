"use client";

import { useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import { Heart, LockKeyhole } from "lucide-react";
import Starfield from "./Starfield";
import PhotoFrame from "./PhotoFrame";
import { FadeIn, PrimaryButton } from "./ui";
import { photos, siteConfig } from "@/lib/config";
import { usePrefersReducedMotion } from "@/hooks/usePrefersReducedMotion";

export default function PasswordGate({ onUnlocked }) {
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [leaving, setLeaving] = useState(false);
  const reduced = usePrefersReducedMotion();

  async function handleSubmit(event) {
    event.preventDefault();
    if (loading || leaving) return;
    if (password.trim().length === 0) {
      setError("Isi password-nya dulu yaa.");
      return;
    }

    setLoading(true);
    setError("");

    try {
      const response = await fetch("/api/unlock", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ password: password.trim() }),
      });
      const data = await response.json();

      if (!response.ok || !data.ok) {
        setError(data.message || "Hehe, password-nya belum tepat. Coba lagi yaa.");
        setPassword("");
        setLoading(false);
        return;
      }

      setLeaving(true);
      setTimeout(
        () => onUnlocked(),
        reduced ? 120 : 950
      );
    } catch {
      setError("Koneksinya lagi kurang bersahabat. Coba lagi yaa.");
      setLoading(false);
    }
  }

  return (
    <section className="relative flex min-h-[100dvh] w-full flex-col items-center justify-center sky-glow px-6 py-14">
      <Starfield count={72} />

      <AnimatePresence>
        {leaving && (
          <motion.div
            key="veil"
            className="pointer-events-none absolute inset-0 z-30 bg-ivory"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            transition={{ duration: reduced ? 0.15 : 0.85, ease: "easeInOut" }}
          />
        )}
      </AnimatePresence>

      <motion.div
        className="relative z-10 flex w-full max-w-[360px] flex-col items-center text-center"
        animate={leaving ? { opacity: 0, y: -10 } : { opacity: 1, y: 0 }}
        transition={{ duration: 0.5 }}
      >
        <FadeIn delay={0.05}>
          <div className="mb-7 flex h-14 w-14 items-center justify-center rounded-full border border-[rgba(185,169,141,0.4)] bg-[rgba(245,240,232,0.05)]">
            <LockKeyhole size={21} strokeWidth={1.5} className="text-champagne" />
          </div>
        </FadeIn>

        <FadeIn delay={0.14}>
          <p className="font-mono-accent mb-3 text-[10px] uppercase tracking-[0.32em] text-champagne">
            private access
          </p>
        </FadeIn>

        <FadeIn delay={0.22}>
          <h1 className="font-display text-balance text-[2.05rem] leading-[1.15] text-ivory">
            {siteConfig.gateTitle}
          </h1>
        </FadeIn>

        <FadeIn delay={0.3}>
          <p className="font-display mt-2 text-[1.65rem] italic text-dusty-rose">
            {siteConfig.recipient}
          </p>
        </FadeIn>

        <FadeIn delay={0.38}>
          <p className="text-pretty mt-6 max-w-[290px] text-[0.92rem] leading-relaxed text-[rgba(245,240,232,0.72)]">
            Ada sesuatu kecil yang ingin kakaa tunjukkan.
          </p>
        </FadeIn>

        <FadeIn delay={0.46} className="w-full">
          <form onSubmit={handleSubmit} className="mt-9 flex w-full flex-col items-center gap-4">
            <label htmlFor="password" className="sr-only">
              Password
            </label>
            <input
              id="password"
              name="password"
              type="password"
              inputMode="numeric"
              autoComplete="current-password"
              placeholder="password"
              className="password-input"
              value={password}
              onChange={(event) => {
                setPassword(event.target.value);
                if (error) setError("");
              }}
              maxLength={32}
              aria-invalid={Boolean(error)}
              aria-describedby={error ? "password-error" : undefined}
              disabled={loading || leaving}
            />

            <div className="min-h-[44px] w-full">
              <AnimatePresence mode="wait">
                {error && (
                  <motion.p
                    key={error}
                    id="password-error"
                    role="alert"
                    className="text-pretty text-[0.85rem] leading-relaxed text-dusty-rose"
                    initial={{ opacity: 0, y: -4 }}
                    animate={{ opacity: 1, y: 0 }}
                    exit={{ opacity: 0 }}
                    transition={{ duration: 0.25 }}
                  >
                    {error}
                  </motion.p>
                )}
              </AnimatePresence>
            </div>

            <PrimaryButton
              type="submit"
              className="w-full"
              disabled={loading || leaving}
            >
              {loading ? (
                <span className="inline-flex items-center gap-2">
                  <motion.span
                    className="inline-block h-4 w-4 rounded-full border-2 border-[rgba(23,25,35,0.25)] border-t-midnight"
                    animate={{ rotate: 360 }}
                    transition={{ repeat: Infinity, duration: 0.8, ease: "linear" }}
                  />
                  membuka...
                </span>
              ) : (
                <>
                  Buka
                  <Heart size={16} strokeWidth={1.8} />
                </>
              )}
            </PrimaryButton>
          </form>
        </FadeIn>

        <FadeIn delay={0.6}>
          <p className="font-mono-accent mt-9 text-[10px] tracking-[0.14em] text-[rgba(245,240,232,0.34)]">
            {siteConfig.tagline}
          </p>
        </FadeIn>

        <FadeIn delay={0.72} className="mt-9 w-full">
          <div className="mx-auto w-full max-w-[218px]">
            <PhotoFrame photo={photos.gate} index={0} maxWidth={218} />
          </div>
        </FadeIn>
      </motion.div>
    </section>
  );
}