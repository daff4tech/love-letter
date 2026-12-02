"use client";

import { useState } from "react";
import { motion } from "framer-motion";
import { ImageOff } from "lucide-react";
import { siteConfig } from "@/lib/config";

function PhotoItem({ photo, index }) {
  const [failed, setFailed] = useState(false);
  const rotations = [-2.2, 1.6, -1.2];
  const rotation = rotations[index % rotations.length];

  return (
    <motion.figure
      className="photo-frame mx-auto w-full max-w-[300px]"
      style={{ rotate: rotation }}
      initial={{ opacity: 0, y: 24 }}
      whileInView={{ opacity: 1, y: 0 }}
      viewport={{ once: true, margin: "-60px" }}
      transition={{ duration: 0.7, delay: index * 0.08, ease: "easeOut" }}
    >
      {failed ? (
        <div className="flex aspect-[899/1600] w-full flex-col items-center justify-center gap-3 rounded-[2px] bg-[rgba(185,169,141,0.16)] px-6 text-center">
          <ImageOff size={26} strokeWidth={1.4} className="text-ink-soft" />
          <p className="font-letter text-[1.05rem] italic leading-snug text-ink-soft">
            tempat buat foto kita
          </p>
          <p className="font-mono-accent text-[9px] tracking-[0.14em] text-ink-soft opacity-70">
            {photo.src}
          </p>
        </div>
      ) : (
        <picture>
          <source srcSet={photo.src.replace(/\.jpg$/, ".webp")} type="image/webp" />
          <img
            src={photo.src}
            alt={photo.alt}
            loading="lazy"
            decoding="async"
            width={899}
            height={1600}
            onError={() => setFailed(true)}
          />
        </picture>
      )}
      <figcaption className="photo-caption">{photo.caption}</figcaption>
    </motion.figure>
  );
}

export default function PhotoGallery() {
  return (
    <div className="flex flex-col gap-12">
      {siteConfig.photos.map((photo, index) => (
        <PhotoItem key={photo.src} photo={photo} index={index} />
      ))}
    </div>
  );
}