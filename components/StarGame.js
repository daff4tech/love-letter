"use client";

import { useMemo, useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import { Sparkles } from "lucide-react";
import Starfield from "./Starfield";
import PhotoFrame from "./PhotoFrame";
import { FadeIn, PrimaryButton } from "./ui";
import { photos } from "@/lib/config";
import { usePrefersReducedMotion } from "@/hooks/usePrefersReducedMotion";

// Pola konstelasi sederhana. Satu bintang sengaja dikosongkan.
const CONSTELLATION = [
  { id: "s1", x: 14, y: 68, r: 2.6 },
  { id: "s2", x: 28, y: 42, r: 2.3 },
  { id: "s3", x: 43, y: 56, r: 2.5 },
  { id: "s4", x: 55, y: 30, r: 2.2 },
  { id: "s5", x: 70, y: 44, r: 2.7, missing: true },
  { id: "s6", x: 84, y: 24, r: 2.3 },
];

const DECOYS = [
  { id: "d1", x: 20, y: 20, r: 1.9 },
  { id: "d2", x: 78, y: 74, r: 2.0 },
  { id: "d3", x: 42, y: 82, r: 1.7 },
  { id: "d4", x: 90, y: 52, r: 1.8 },
  { id: "d5", x: 10, y: 42, r: 1.6 },
];

const PATH_ORDER = ["s1", "s2", "s3", "s4", "s5", "s6"];
const ALL_STARS = [...CONSTELLATION, ...DECOYS];

export default function StarGame({ onComplete }) {
  const reduced = usePrefersReducedMotion();
  const [wrongId, setWrongId] = useState(null);
  const [solved, setSolved] = useState(false);
  const [attempts, setAttempts] = useState(0);

  const starMap = useMemo(() => {
    const map = {};
    ALL_STARS.forEach((star) => {
      map[star.id] = star;
    });
    return map;
  }, []);

  const pathPoints = PATH_ORDER.map((id) => `${starMap[id].x},${starMap[id].y}`).join(" ");

  function handlePick(star) {
    if (solved) return;

    if (star.missing) {
      setSolved(true);
      setWrongId(null);
      return;
    }

    setAttempts((value) => value + 1);
    setWrongId(star.id);
    setTimeout(() => setWrongId((current) => (current === star.id ? null : current)), 650);
  }

  return (
    <section className="relative flex min-h-[100dvh] w-full flex-col items-center sky-glow-soft px-5 pb-14 pt-12">
      <Starfield count={80} seed={21} />

      <div className="relative z-10 flex w-full max-w-[430px] flex-1 flex-col items-center">
        <FadeIn delay={0.05}>
          <p className="font-mono-accent text-[10px] uppercase tracking-[0.3em] text-champagne">
            find the missing star
          </p>
        </FadeIn>

        <FadeIn delay={0.13}>
          <h2 className="font-display text-balance mt-3 text-center text-[1.75rem] leading-snug text-ivory">
            Langitnya belum lengkap.
          </h2>
        </FadeIn>

        <FadeIn delay={0.21}>
          <p className="text-pretty mt-3 max-w-[310px] text-center text-[0.9rem] leading-relaxed text-[rgba(245,240,232,0.7)]">
            Ada satu bintang yang belum pulang ke polanya. Sentuh bintang yang menurutmu hilang.
          </p>
        </FadeIn>

        <FadeIn delay={0.3} className="mt-6 w-full">
          <div className="relative mx-auto aspect-square w-full max-w-[380px]">
            <svg
              viewBox="0 0 100 100"
              className="absolute inset-0 h-full w-full"
              aria-hidden="true"
            >
              <motion.polyline
                points={pathPoints}
                fill="none"
                stroke="rgba(185,169,141,0.5)"
                strokeWidth="0.32"
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeDasharray="1.5 1.7"
                initial={false}
                animate={solved ? { opacity: 0.95 } : { opacity: 0.45 }}
              />
              {solved &&
                PATH_ORDER.slice(0, -1).map((id, index) => {
                  const from = starMap[id];
                  const to = starMap[PATH_ORDER[index + 1]];
                  return (
                    <motion.line
                      key={`${id}-${PATH_ORDER[index + 1]}`}
                      x1={from.x}
                      y1={from.y}
                      x2={to.x}
                      y2={to.y}
                      stroke="rgba(245,240,232,0.92)"
                      strokeWidth="0.4"
                      strokeLinecap="round"
                      initial={{ pathLength: 0, opacity: 0 }}
                      animate={{ pathLength: 1, opacity: 1 }}
                      transition={{
                        duration: reduced ? 0.1 : 0.75,
                        delay: reduced ? 0 : 0.25 + index * 0.18,
                        ease: "easeInOut",
                      }}
                    />
                  );
                })}
            </svg>

            {ALL_STARS.map((star) => {
              const isMissing = Boolean(star.missing);
              const isWrong = wrongId === star.id;
              const isFound = solved && isMissing;

              return (
                <motion.button
                  key={star.id}
                  type="button"
                  aria-label={
                    isMissing
                      ? "Bintang yang mungkin hilang"
                      : `Bintang di posisi ${star.x}, ${star.y}`
                  }
                  onClick={() => handlePick(star)}
                  className="absolute flex items-center justify-center"
                  style={{
                    left: `${star.x}%`,
                    top: `${star.y}%`,
                    width: 52,
                    height: 52,
                    marginLeft: -26,
                    marginTop: -26,
                    background: "transparent",
                    border: "none",
                    cursor: solved ? "default" : "pointer",
                    touchAction: "manipulation",
                  }}
                  animate={
                    isWrong
                      ? { x: [0, -5, 5, -3, 3, 0] }
                      : isFound
                        ? { scale: [1, 1.35, 1] }
                        : { scale: 1 }
                  }
                  transition={{ duration: isWrong ? 0.5 : 0.8 }}
                >
                  <span
                    className="relative flex items-center justify-center"
                    style={{ width: 30, height: 30 }}
                  >
                    {isMissing && !solved && (
                      <motion.span
                        className="absolute rounded-full border border-dashed"
                        style={{
                          width: 26,
                          height: 26,
                          borderColor: "rgba(185,169,141,0.45)",
                        }}
                        animate={{ opacity: [0.35, 0.85, 0.35] }}
                        transition={{ duration: 2.8, repeat: Infinity, ease: "easeInOut" }}
                      />
                    )}

                    {(!isMissing || solved) && (
                      <motion.span
                        className="block rounded-full"
                        style={{
                          width: star.r * 2.6,
                          height: star.r * 2.6,
                          background: isFound ? "#fff8ea" : "rgba(245,240,232,0.95)",
                          boxShadow: isFound
                            ? "0 0 12px 5px rgba(255,244,214,0.95), 0 0 42px 16px rgba(198,167,161,0.6)"
                            : "0 0 8px 2px rgba(245,240,232,0.45)",
                        }}
                        initial={false}
                        animate={
                          isFound
                            ? { scale: [0.4, 1.5, 1], opacity: 1 }
                            : { scale: 1, opacity: isWrong ? 0.35 : 1 }
                        }
                        transition={{ duration: isFound ? 1 : 0.3 }}
                      />
                    )}

                    {isFound && !reduced && (
                      <>
                        {[0, 1, 2].map((ring) => (
                          <motion.span
                            key={ring}
                            className="absolute rounded-full border"
                            style={{
                              width: 24,
                              height: 24,
                              borderColor: "rgba(245,240,232,0.65)",
                            }}
                            initial={{ scale: 0.4, opacity: 0.9 }}
                            animate={{ scale: 3.1, opacity: 0 }}
                            transition={{
                              duration: 1.7,
                              delay: 0.2 + ring * 0.35,
                              repeat: Infinity,
                              repeatDelay: 0.7,
                              ease: "easeOut",
                            }}
                          />
                        ))}
                      </>
                    )}
                  </span>
                </motion.button>
              );
            })}
          </div>
        </FadeIn>

        <div className="mt-4 min-h-[52px] w-full px-2 text-center">
          <AnimatePresence mode="wait">
            {!solved && wrongId && (
              <motion.p
                key={`wrong-${attempts}`}
                className="text-pretty text-[0.88rem] text-dusty-rose"
                initial={{ opacity: 0, y: 6 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0 }}
              >
                Belum yang itu. Perhatikan polanya baik-baik yaa.
              </motion.p>
            )}
          </AnimatePresence>
        </div>

        <AnimatePresence>
          {solved && (
            <motion.div
              className="mt-2 flex w-full flex-col items-center text-center"
              initial={{ opacity: 0, y: 18 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.7, delay: reduced ? 0.1 : 1.15, ease: "easeOut" }}
            >
              <div className="mb-4 flex items-center gap-2 text-champagne">
                <Sparkles size={17} strokeWidth={1.6} />
                <span className="font-mono-accent text-[10px] uppercase tracking-[0.28em]">
                  constellation complete
                </span>
                <Sparkles size={17} strokeWidth={1.6} />
              </div>

              <h3 className="font-display text-[2rem] italic text-ivory">
                You found it.
              </h3>
              <p className="text-pretty mt-3 max-w-[320px] text-[0.95rem] leading-relaxed text-[rgba(245,240,232,0.8)]">
                selamattt sayangg, sekarang ada sesuatu yang mau kakaa kasih.
              </p>

              <div className="mx-auto mt-7 w-full max-w-[208px]">
                <PhotoFrame photo={photos.game} index={1} maxWidth={208} />
              </div>

              <PrimaryButton className="mt-7 w-full max-w-[320px]" onClick={onComplete}>
                bukaaa suratnya yaa sayngg
              </PrimaryButton>
            </motion.div>
          )}
        </AnimatePresence>
      </div>
    </section>
  );
}