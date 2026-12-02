"use client";

import { useState } from "react";
import { motion } from "framer-motion";
import { ImageOff } from "lucide-react";
import { usePrefersReducedMotion } from "@/hooks/usePrefersReducedMotion";

const ROTATIONS = [-2.2, 1.6, -1.2, 2.4];

export default function PhotoFrame({
  photo,
  index = 0,
  rotation,
  maxWidth = 300,
  className = "",
  priority = false,
}) {
  const [failed, setFailed] = useState(false);
  const reduced = usePrefersReducedMotion();
  const rotate = rotation ?? ROTATIONS[index % ROTATIONS.length];
  // Browser lama tanpa IntersectionObserver tetap menampilkan foto.
  const canObserve =
    typeof window !== "undefined" && "IntersectionObserver" in window;

  return (
    <motion.figure
      className={`photo-frame ${className}`}
      style={{ rotate, maxWidth }}
      initial={reduced || !canObserve ? false : { opacity: 0, y: 22 }}
      whileInView={{ opacity: 1, y: 0 }}
      viewport={{ once: true, margin: "-40px" }}
      transition={{ duration: 0.65, ease: "easeOut" }}
    >
      {failed ? (
        <div className="flex aspect-[899/1600] w-full flex-col items-center justify-center gap-3 rounded-[2px] bg-[rgba(185,169,141,0.16)] px-5 text-center">
          <ImageOff size={24} strokeWidth={1.4} className="text-ink-soft" />
          <p className="font-letter text-[1rem] italic leading-snug text-ink-soft">
            tempat buat foto kita
          </p>
          <p className="font-mono-accent break-all text-[9px] tracking-[0.1em] text-ink-soft opacity-70">
            {photo.src}
          </p>
        </div>
      ) : (
        <picture>
          <source
            srcSet={photo.src.replace(/\.jpg$/, ".webp")}
            type="image/webp"
          />
          <img
            src={photo.src}
            alt={photo.alt}
            loading={priority ? "eager" : "lazy"}
            decoding="async"
            width={899}
            height={1600}
            onError={() => setFailed(true)}
          />
        </picture>
      )}
      {photo.caption && (
        <figcaption className="photo-caption">{photo.caption}</figcaption>
      )}
    </motion.figure>
  );
}