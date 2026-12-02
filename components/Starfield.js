"use client";

import { useMemo } from "react";
import { usePrefersReducedMotion } from "@/hooks/usePrefersReducedMotion";

function seededRandom(seed) {
  let value = seed;
  return () => {
    value = (value * 9301 + 49297) % 233280;
    return value / 233280;
  };
}

export default function Starfield({ count = 60, seed = 7 }) {
  const reduced = usePrefersReducedMotion();
  const stars = useMemo(() => {
    const random = seededRandom(seed);
    return Array.from({ length: count }, (_, index) => {
      const size = 0.8 + random() * 1.9;
      return {
        id: index,
        left: `${(random() * 100).toFixed(2)}%`,
        top: `${(random() * 100).toFixed(2)}%`,
        size: `${size.toFixed(2)}px`,
        opacity: 0.25 + random() * 0.6,
        duration: `${(3.2 + random() * 4.5).toFixed(2)}s`,
        delay: `${(random() * 6).toFixed(2)}s`,
      };
    });
  }, [count, seed]);

  return (
    <div className="starfield" aria-hidden="true">
      {stars.map((star) => (
        <span
          key={star.id}
          className="star"
          style={{
            left: star.left,
            top: star.top,
            width: star.size,
            height: star.size,
            opacity: reduced ? 0.55 : star.opacity,
            "--twinkle-duration": star.duration,
            "--twinkle-delay": star.delay,
            animationPlayState: reduced ? "paused" : "running",
          }}
        />
      ))}
    </div>
  );
}