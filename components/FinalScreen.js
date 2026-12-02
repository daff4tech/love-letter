"use client";

import { motion } from "framer-motion";
import { Heart, RotateCcw } from "lucide-react";
import Starfield from "./Starfield";
import PhotoFrame from "./PhotoFrame";
import { FadeIn, GhostButton } from "./ui";
import { photos } from "@/lib/config";
import { finalCopy } from "@/lib/letter";

export default function FinalScreen({ onRestart }) {
  return (
    <section className="relative flex min-h-[100dvh] w-full flex-col items-center justify-center sky-glow px-6 pb-24 pt-16 text-center">
      <Starfield count={56} seed={77} />

      <div className="relative z-10 flex w-full max-w-[380px] flex-col items-center">
        <FadeIn delay={0.05}>
          <div className="flex h-14 w-14 items-center justify-center rounded-full border border-[rgba(198,167,161,0.45)] bg-[rgba(198,167,161,0.08)]">
            <Heart
              size={22}
              strokeWidth={1.5}
              className="text-dusty-rose"
              fill="rgba(198,167,161,0.3)"
            />
          </div>
        </FadeIn>

        <FadeIn delay={0.16}>
          <h2 className="font-display text-balance mt-8 text-[1.9rem] leading-[1.25] text-ivory">
            {finalCopy.title}
          </h2>
        </FadeIn>

        <FadeIn delay={0.28}>
          <p className="font-letter text-pretty mt-6 text-[1.35rem] leading-relaxed text-[rgba(245,240,232,0.86)]">
            {finalCopy.body}
          </p>
        </FadeIn>

        <FadeIn delay={0.42} className="w-full">
          <div className="mx-auto mt-10 w-full max-w-[218px]">
            <PhotoFrame photo={photos.final} index={2} maxWidth={218} />
          </div>
        </FadeIn>

        <FadeIn delay={0.5}>
          <div className="mx-auto mt-10 h-px w-16 bg-[rgba(185,169,141,0.45)]" />
        </FadeIn>

        <FadeIn delay={0.58}>
          <p className="font-mono-accent mt-6 text-[11px] tracking-[0.12em] text-champagne">
            {finalCopy.credit}
          </p>
        </FadeIn>

        <FadeIn delay={0.62}>
          <GhostButton className="mt-10" onClick={onRestart}>
            <RotateCcw size={14} strokeWidth={1.8} />
            {finalCopy.backButton}
          </GhostButton>
        </FadeIn>

        <FadeIn delay={0.78}>
          <p className="font-mono-accent mt-14 text-[9px] uppercase tracking-[0.3em] text-[rgba(245,240,232,0.3)]">
            5 september · hari pertama kita dekat
          </p>
        </FadeIn>
      </div>
    </section>
  );
}