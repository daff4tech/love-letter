"use client";

import { useEffect, useRef, useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import { Music2, Pause, Play, Volume2, VolumeX } from "lucide-react";
import { siteConfig } from "@/lib/config";

// Player bersifat opsional: jika file audio tidak tersedia, UI tetap tenang.
export default function MusicPlayer({ active }) {
  const audioRef = useRef(null);
  const [available, setAvailable] = useState(false);
  const [playing, setPlaying] = useState(false);
  const [muted, setMuted] = useState(false);
  const [expanded, setExpanded] = useState(false);

  useEffect(() => {
    if (!active) return;
    const audio = audioRef.current;
    if (!audio) return;

    const handleCanPlay = () => setAvailable(true);
    const handleError = () => setAvailable(false);
    const handleEnded = () => setPlaying(false);

    audio.addEventListener("canplaythrough", handleCanPlay);
    audio.addEventListener("error", handleError);
    audio.addEventListener("ended", handleEnded);

    // Cek ketersediaan file tanpa memulai playback otomatis.
    audio.load();

    return () => {
      audio.removeEventListener("canplaythrough", handleCanPlay);
      audio.removeEventListener("error", handleError);
      audio.removeEventListener("ended", handleEnded);
    };
  }, [active]);

  async function togglePlay() {
    const audio = audioRef.current;
    if (!audio || !available) return;

    if (playing) {
      audio.pause();
      setPlaying(false);
      return;
    }

    try {
      await audio.play();
      setPlaying(true);
    } catch {
      setPlaying(false);
      setAvailable(false);
    }
  }

  function toggleMute() {
    const audio = audioRef.current;
    if (!audio) return;
    const next = !muted;
    audio.muted = next;
    setMuted(next);
  }

  if (!active) return null;

  return (
    <div className="music-dock">
      <audio ref={audioRef} src={siteConfig.musicSrc} preload="none" loop />

      <motion.div
        className="music-pill"
        initial={{ opacity: 0, y: 16 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.5, delay: 0.4 }}
      >
        <button
          type="button"
          onClick={() => setExpanded((value) => !value)}
          aria-label={expanded ? "Sembunyikan info musik" : "Tampilkan info musik"}
          aria-expanded={expanded}
        >
          <Music2 size={17} strokeWidth={1.7} className="text-champagne" />
        </button>

        <AnimatePresence initial={false}>
          {expanded && (
            <motion.span
              className="music-title"
              initial={{ width: 0, opacity: 0 }}
              animate={{ width: "auto", opacity: 1 }}
              exit={{ width: 0, opacity: 0 }}
              transition={{ duration: 0.25 }}
              title={siteConfig.musicTitle}
            >
              {siteConfig.musicTitle}
            </motion.span>
          )}
        </AnimatePresence>

        {available ? (
          <>
            <button
              type="button"
              onClick={togglePlay}
              aria-label={playing ? "Jeda musik" : "Putar musik"}
            >
              {playing ? (
                <Pause size={17} strokeWidth={1.8} />
              ) : (
                <Play size={17} strokeWidth={1.8} />
              )}
            </button>
            <button
              type="button"
              onClick={toggleMute}
              aria-label={muted ? "Nyalakan suara" : "Bisukan musik"}
            >
              {muted ? (
                <VolumeX size={17} strokeWidth={1.8} />
              ) : (
                <Volume2 size={17} strokeWidth={1.8} />
              )}
            </button>
          </>
        ) : (
          <span className="pr-2 font-mono-accent text-[9px] uppercase tracking-[0.16em] text-[rgba(245,240,232,0.45)]">
            musik belum tersedia
          </span>
        )}
      </motion.div>
    </div>
  );
}