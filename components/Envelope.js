"use client";

import { useEffect, useState } from "react";
import { motion } from "framer-motion";
import Starfield from "./Starfield";
import PhotoFrame from "./PhotoFrame";
import { FadeIn } from "./ui";
import { photos } from "@/lib/config";
import { letterMeta } from "@/lib/letter";
import { usePrefersReducedMotion } from "@/hooks/usePrefersReducedMotion";

export default function Envelope({ onOpen }) {
  const reduced = usePrefersReducedMotion();
  const [opening, setOpening] = useState(false);

  useEffect(() => {
    if (!opening) return;
    const timer = setTimeout(() => onOpen(), reduced ? 250 : 1500);
    return () => clearTimeout(timer);
  }, [opening, onOpen, reduced]);

  return (
    <section className="relative flex min-h-[100dvh] w-full flex-col items-center justify-center sky-glow-soft px-6 py-14">
      <Starfield count={44} seed={43} />

      <div className="relative z-10 flex w-full max-w-[380px] flex-col items-center text-center">
        <FadeIn delay={0.05}>
          <p className="font-mono-accent text-[10px] uppercase tracking-[0.3em] text-champagne">
            a letter for you
          </p>
        </FadeIn>

        <FadeIn delay={0.14}>
          <h2 className="font-display text-balance mt-3 text-[1.85rem] leading-snug text-ivory">
            {letterMeta.title}
          </h2>
        </FadeIn>

        <FadeIn delay={0.22}>
          <p className="font-letter mt-2 text-[1.1rem] italic text-[rgba(245,240,232,0.7)]">
            {letterMeta.date}
          </p>
        </FadeIn>

        <FadeIn delay={0.32} className="mt-12 w-full">
          <div className="envelope-scene flex justify-center">
            <button
              type="button"
              className="envelope-touch"
              onClick={() => !opening && setOpening(true)}
              disabled={opening}
              aria-label={opening ? "Sedang membuka surat" : "Buka surat"}
            >
            <motion.div
              className="envelope-body"
              animate={
                opening
                  ? { y: reduced ? 0 : [0, -10, 0], scale: reduced ? 1 : [1, 1.04, 1] }
                  : { y: [0, -7, 0] }
              }
              transition={
                opening
                  ? { duration: 1.1, ease: "easeInOut" }
                  : { duration: 4.5, repeat: Infinity, ease: "easeInOut" }
              }
            >
              <motion.div
                className="envelope-flap"
                initial={false}
                animate={opening ? { rotateX: 180, zIndex: 1 } : { rotateX: 0 }}
                transition={{ duration: reduced ? 0.15 : 0.8, ease: [0.4, 0, 0.2, 1] }}
              />
              <div className="envelope-letter-preview">
                <motion.span
                  className="font-letter text-[1.05rem] italic text-ink-soft"
                  animate={opening ? { opacity: 0.35 } : { opacity: 1 }}
                >
                  untuk adee luna
                </motion.span>
              </div>
              <div className="envelope-pocket" />
              <motion.div
                className="envelope-seal"
                animate={opening ? { scale: 0, opacity: 0, rotate: -25 } : { scale: 1, opacity: 1 }}
                transition={{ duration: 0.35 }}
              >
                A
              </motion.div>
            </motion.div>
            </button>
          </div>
        </FadeIn>

        <FadeIn delay={0.44} className="mt-9 w-full">
          <div className="mx-auto w-full max-w-[200px]">
            <PhotoFrame photo={photos.envelope} index={2} maxWidth={200} />
          </div>
        </FadeIn>

        <FadeIn delay={0.54} className="mt-9 w-full">
          {!opening ? (
            <p className="font-mono-accent text-[11px] tracking-[0.18em] text-[rgba(245,240,232,0.6)]">
              tekan amplopnya, yaa
            </p>
          ) : (
            <p className="font-mono-accent text-[11px] tracking-[0.18em] text-champagne">
              membuka lipatan kertas...
            </p>
          )}
        </FadeIn>
      </div>
    </section>
  );
}