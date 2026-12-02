"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import { ChevronDown, FastForward, Heart } from "lucide-react";
import PhotoGallery from "./PhotoGallery";
import PhotoFrame from "./PhotoFrame";
import { photos } from "@/lib/config";
import { letterMeta, letterSections } from "@/lib/letter";
import { usePrefersReducedMotion } from "@/hooks/usePrefersReducedMotion";

// Kecepatan dibuat tetap nyaman dibaca, tetapi seluruh surat selesai
// dalam kisaran 10 detik. Pembaca juga bisa langsung menampilkan semua teks.
const TYPE_INTERVAL_MS = 16;
const CHARS_PER_TICK = 3;
const PUNCTUATION_PAUSE_MS = 70;

function useTypewriter(text, { active, reduced, onDone }) {
  const [length, setLength] = useState(0);
  const doneRef = useRef(false);

  useEffect(() => {
    if (!active || reduced) return;

    let index = 0;
    let timer;

    const tick = () => {
      index = Math.min(text.length, index + CHARS_PER_TICK);
      setLength(index);
      if (index >= text.length) {
        if (!doneRef.current) {
          doneRef.current = true;
          onDone?.();
        }
        return;
      }
      const char = text[index - 1];
      const pause = /[,.!?]/.test(char) ? PUNCTUATION_PAUSE_MS : 0;
      timer = setTimeout(tick, TYPE_INTERVAL_MS + pause);
    };

    timer = setTimeout(tick, TYPE_INTERVAL_MS);
    return () => clearTimeout(timer);
  }, [active, reduced, text, onDone]);

  useEffect(() => {
    if (!active || !reduced || doneRef.current) return;
    doneRef.current = true;
    const timer = setTimeout(() => onDone?.(), 0);
    return () => clearTimeout(timer);
  }, [active, reduced, onDone]);

  const effectiveLength = reduced ? text.length : length;
  return {
    visible: text.slice(0, effectiveLength),
    done: effectiveLength >= text.length,
  };
}

function LetterParagraph({ section, active, reduced, onComplete, showCaret }) {
  const handleDone = useCallback(() => onComplete(section.id), [onComplete, section.id]);
  const { visible, done } = useTypewriter(section.text, {
    active,
    reduced,
    onDone: handleDone,
  });

  return (
    <p className="letter-text text-pretty">
      {visible}
      {showCaret && !done && <span className="typing-caret" aria-hidden="true" />}
    </p>
  );
}

export default function Letter({ onFinish }) {
  const reduced = usePrefersReducedMotion();
  const [activeIndex, setActiveIndex] = useState(0);
  const [completed, setCompleted] = useState([]);
  const [showAll, setShowAll] = useState(false);
  const [showPhotos, setShowPhotos] = useState(false);
  const paperRef = useRef(null);

  const handleComplete = useCallback((id) => {
    setCompleted((prev) => (prev.includes(id) ? prev : [...prev, id]));
    setActiveIndex((current) => {
      const currentIndex = letterSections.findIndex((section) => section.id === id);
      if (currentIndex === current && current < letterSections.length - 1) {
        return current + 1;
      }
      return current;
    });
  }, []);

  const handleShowAll = useCallback(() => {
    setShowAll(true);
    setCompleted(letterSections.map((section) => section.id));
    setActiveIndex(letterSections.length - 1);
  }, []);

  const allDone = showAll || completed.length >= letterSections.length;

  useEffect(() => {
    if (allDone) {
      const timer = setTimeout(() => setShowPhotos(true), reduced ? 100 : 650);
      return () => clearTimeout(timer);
    }
  }, [allDone, reduced]);

  const visibleSections = useMemo(() => {
    if (showAll || reduced) return letterSections.length;
    return Math.min(activeIndex + 1, letterSections.length);
  }, [activeIndex, showAll, reduced]);

  return (
    <section className="relative min-h-[100dvh] w-full bg-[linear-gradient(180deg,#171923_0%,#1d202c_42%,#23202a_100%)] px-4 pb-32 pt-12">
      <div className="pointer-events-none absolute inset-x-0 top-0 h-64 bg-[radial-gradient(80%_100%_at_50%_0%,rgba(185,169,141,0.14),rgba(23,25,35,0))]" />

      <div className="relative mx-auto flex w-full max-w-[640px] flex-col items-center">
        <motion.div
          className="mb-6 flex flex-col items-center text-center"
          initial={{ opacity: 0, y: -8 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.7 }}
        >
          <p className="font-mono-accent text-[10px] uppercase tracking-[0.3em] text-champagne">
            a letter, only for you
          </p>
          <h2 className="font-display mt-3 text-[1.9rem] text-ivory">
            {letterMeta.title}
          </h2>
          <p className="font-letter mt-1 text-[1.08rem] italic text-[rgba(245,240,232,0.72)]">
            {letterMeta.date}
          </p>
        </motion.div>

        <motion.article
          ref={paperRef}
          className="letter-paper w-full px-6 py-9 sm:px-10 sm:py-12"
          initial={reduced ? { opacity: 0 } : { opacity: 0, y: 60, rotateX: -8 }}
          animate={{ opacity: 1, y: 0, rotateX: 0 }}
          transition={{ duration: reduced ? 0.25 : 1, ease: [0.22, 0.61, 0.36, 1] }}
        >
          <header className="relative mb-8 border-b border-[rgba(90,72,48,0.16)] pb-6 text-center">
            <p className="font-mono-accent text-[9px] uppercase tracking-[0.28em] text-ink-soft">
              untuk
            </p>
            <p className="font-display mt-2 text-[1.6rem] text-ink">
              {letterMeta.to}
            </p>
          </header>

          <div className="relative flex flex-col gap-7">
            {letterSections.slice(0, visibleSections).map((section, index) => {
              const isActive = index === activeIndex && !showAll;
              const alreadyDone = completed.includes(section.id);
              return (
                <motion.div
                  key={section.id}
                  initial={reduced ? false : { opacity: 0, y: 12 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ duration: 0.55, ease: "easeOut" }}
                >
                  {showAll || alreadyDone ? (
                    <p className="letter-text text-pretty">{section.text}</p>
                  ) : (
                    <LetterParagraph
                      section={section}
                      active={isActive}
                      reduced={reduced}
                      onComplete={handleComplete}
                      showCaret={isActive}
                    />
                  )}

                  {/* Foto diselipkan di sela surat, bukan hanya di akhir. */}
                  {section.id === "kenangan" && (
                    <div className="mx-auto mt-8 w-full max-w-[268px]">
                      <PhotoFrame photo={photos.letter[0]} index={1} />
                    </div>
                  )}
                  {section.id === "harapan" && (
                    <div className="mx-auto mt-8 w-full max-w-[244px]">
                      <PhotoFrame photo={photos.letter[1]} index={0} />
                    </div>
                  )}
                </motion.div>
              );
            })}
          </div>

          <footer className="relative mt-10 flex flex-col items-end border-t border-[rgba(90,72,48,0.16)] pt-6 text-right">
            <p className="font-letter text-[1.08rem] italic text-ink-soft">
              dari yang selalu doain kamu,
            </p>
            <p className="font-display mt-1 text-[1.45rem] text-ink">
              {letterMeta.from}
            </p>
            <Heart
              size={16}
              strokeWidth={1.6}
              className="mt-3 text-dusty-rose"
              fill="rgba(198,167,161,0.35)"
            />
          </footer>
        </motion.article>

        <AnimatePresence>
          {!allDone && (
            <motion.div
              className="pointer-events-none sticky bottom-5 z-20 mt-6 flex justify-center [&>button]:pointer-events-auto"
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: 8 }}
              transition={{ duration: 0.4 }}
            >
              <button
                type="button"
                onClick={handleShowAll}
                className="inline-flex min-h-[46px] items-center gap-2 rounded-full border border-[rgba(185,169,141,0.4)] bg-[rgba(23,25,35,0.88)] px-5 text-[0.82rem] text-champagne shadow-[0_10px_30px_rgba(0,0,0,0.35)] backdrop-blur-md transition-colors hover:text-ivory"
              >
                <FastForward size={15} strokeWidth={1.7} />
                tampilkan semua teks
              </button>
            </motion.div>
          )}
        </AnimatePresence>

        <AnimatePresence>
          {showPhotos && (
            <motion.div
              className="mt-16 w-full"
              initial={{ opacity: 0, y: 14 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.7 }}
            >
              <div className="flex flex-col items-center text-center">
                <p className="font-mono-accent text-[10px] uppercase tracking-[0.3em] text-champagne">
                  sedikit jejak kita
                </p>
                <p className="font-letter text-pretty mt-3 max-w-[320px] text-[1.18rem] italic leading-relaxed text-[rgba(245,240,232,0.78)]">
                  beberapa potret yang aku simpan baik-baik.
                </p>
              </div>

              <div className="mt-8">
                <PhotoGallery />
              </div>

              <div className="mt-14 flex flex-col items-center">
                <p className="font-letter text-pretty text-center text-[1.2rem] italic leading-relaxed text-[rgba(245,240,232,0.82)]">
                  masih ada satu halaman lagi.
                </p>
                <motion.button
                  type="button"
                  onClick={onFinish}
                  className="mt-5 flex h-12 w-12 items-center justify-center rounded-full border border-[rgba(185,169,141,0.45)] text-champagne"
                  animate={reduced ? {} : { y: [0, 6, 0] }}
                  transition={{ duration: 2, repeat: Infinity, ease: "easeInOut" }}
                  whileTap={{ scale: 0.94 }}
                  aria-label="Lanjut ke halaman penutup"
                >
                  <ChevronDown size={21} strokeWidth={1.6} />
                </motion.button>
              </div>
            </motion.div>
          )}
        </AnimatePresence>
      </div>
    </section>
  );
}