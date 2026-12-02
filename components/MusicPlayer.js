"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import { Music2, Pause, Play, Volume2, VolumeX } from "lucide-react";
import { siteConfig } from "@/lib/config";

const START_SECONDS = siteConfig.musicStartSeconds ?? 0;
const TARGET_VOLUME = Math.min(1, Math.max(0, siteConfig.musicVolume ?? 1));
const FADE_IN_SECONDS = Math.max(0, siteConfig.musicFadeInSeconds ?? 0);
const FADE_OUT_SECONDS = Math.max(0, siteConfig.musicFadeOutSeconds ?? 0);

// Transisi volume memakai requestAnimationFrame agar tetap halus (~60fps).
function fadeVolume(audio, target, durationSeconds, tokenRef) {
  const token = Symbol("fade");
  tokenRef.current = token;

  if (!audio) return Promise.resolve(false);
  const to = Math.min(1, Math.max(0, target));
  const duration = Math.max(0, durationSeconds) * 1000;
  const from = Number.isFinite(audio.volume) ? audio.volume : to;
  const startAt = performance.now();

  const apply = (value) => {
    audio.volume = Math.min(1, Math.max(0, value));
  };

  if (duration <= 0 || Math.abs(from - to) < 0.001) {
    apply(to);
    return Promise.resolve(true);
  }

  return new Promise((resolve) => {
    const tick = (now) => {
      if (tokenRef.current !== token) {
        resolve(false);
        return;
      }
      const progress = Math.min(1, (now - startAt) / duration);
      // easeOut: cepat terlihat di awal, lalu lembut mendekati target.
      const eased = 1 - Math.pow(1 - progress, 2);
      apply(from + (to - from) * eased);
      if (progress < 1) {
        requestAnimationFrame(tick);
      } else {
        resolve(true);
      }
    };
    requestAnimationFrame(tick);
  });
}

function seekToStart(audio) {
  if (!audio || START_SECONDS <= 0) return true;
  try {
    // duration masih NaN sebelum metadata tersedia: jangan kunci status seek,
    // supaya loadedmetadata bisa mengulang seek dengan benar.
    if (Number.isNaN(audio.duration)) return false;
    if (Number.isFinite(audio.duration) && audio.duration > 0) {
      if (START_SECONDS >= audio.duration) return true;
    }
    if (Math.abs(audio.currentTime - START_SECONDS) > 0.35) {
      audio.currentTime = START_SECONDS;
      return true;
    }
    return true;
  } catch {
    // Metadata belum siap. Akan dicoba lagi saat loadedmetadata.
    return false;
  }
}

// Player mencoba autoplay sejak halaman dibuka. Browser HP umumnya baru
// mengizinkan suara setelah interaksi pertama, jadi player juga mendengarkan
// sentuhan/keyboard pertama lalu langsung memulai musik tanpa tombol play.
export default function MusicPlayer({ active, playSignal = 0 }) {
  const audioRef = useRef(null);
  const wantsToPlayRef = useRef(true);
  const hasSeekedRef = useRef(false);
  const fadeTokenRef = useRef(null);
  const resumeFadeRef = useRef(false);
  const [available, setAvailable] = useState(false);
  const [playing, setPlaying] = useState(false);
  const [muted, setMuted] = useState(false);
  const [expanded, setExpanded] = useState(false);
  const [waitingGesture, setWaitingGesture] = useState(false);

  const startPlayback = useCallback(async () => {
    const audio = audioRef.current;
    if (!audio || !wantsToPlayRef.current) return;

    try {
      audio.muted = false;
      if (!hasSeekedRef.current && seekToStart(audio)) {
        hasSeekedRef.current = true;
      }
      // Pertama kali mulai dari volume 0 agar tidak mendadak kencang.
      const fadeFromStart = !resumeFadeRef.current;
      if (fadeFromStart) applyVolume(audio, 0);
      await audio.play();
      resumeFadeRef.current = true;
      setMuted(false);
      setPlaying(true);
      setWaitingGesture(false);
      if (fadeFromStart) {
        fadeVolume(audio, TARGET_VOLUME, FADE_IN_SECONDS, fadeTokenRef);
      }
    } catch {
      // Autoplay bersuara diblokir: tunggu sentuhan pertama pengguna.
      setPlaying(false);
      setWaitingGesture(true);
    }
  }, []);

  useEffect(() => {
    if (!active) return;
    const audio = audioRef.current;
    if (!audio) return;

    const handleCanPlay = () => {
      if (seekToStart(audio)) hasSeekedRef.current = true;
      setAvailable(true);
    };
    const handleLoadedMetadata = () => {
      if (!hasSeekedRef.current && seekToStart(audio)) {
        hasSeekedRef.current = true;
      }
    };
    const handleError = () => setAvailable(false);
    const handleEnded = () => setPlaying(false);
    const handlePause = () => setPlaying(false);
    const handlePlay = () => {
      // Begitu suara benar-benar jalan, kontrol harus langsung tersedia
      // meskipun event canplaythrough belum sempat terpanggil.
      setAvailable(true);
      setPlaying(true);
      setWaitingGesture(false);
    };

    audio.addEventListener("canplaythrough", handleCanPlay);
    audio.addEventListener("loadeddata", handleCanPlay);
    audio.addEventListener("loadedmetadata", handleLoadedMetadata);
    audio.addEventListener("error", handleError);
    audio.addEventListener("ended", handleEnded);
    audio.addEventListener("pause", handlePause);
    audio.addEventListener("play", handlePlay);

    audio.load();

    return () => {
      audio.removeEventListener("canplaythrough", handleCanPlay);
      audio.removeEventListener("loadeddata", handleCanPlay);
      audio.removeEventListener("loadedmetadata", handleLoadedMetadata);
      audio.removeEventListener("error", handleError);
      audio.removeEventListener("ended", handleEnded);
      audio.removeEventListener("pause", handlePause);
      audio.removeEventListener("play", handlePlay);
    };
  }, [active]);

  // Percobaan autoplay saat player aktif / setelah tombol Buka ditekan.
  useEffect(() => {
    if (!active) return;
    wantsToPlayRef.current = true;
    const timer = setTimeout(() => {
      startPlayback();
    }, 220);
    return () => clearTimeout(timer);
  }, [active, playSignal, startPlayback]);

  function applyVolume(audio, value) {
    audio.volume = Math.min(1, Math.max(0, value));
  }

  // Sentuhan atau keyboard pertama membuka kunci autoplay di HP.
  useEffect(() => {
    if (!active || !waitingGesture) return;

    const unlock = () => {
      startPlayback();
    };

    window.addEventListener("pointerdown", unlock, { once: true, passive: true });
    window.addEventListener("touchstart", unlock, { once: true, passive: true });
    window.addEventListener("keydown", unlock, { once: true });

    return () => {
      window.removeEventListener("pointerdown", unlock);
      window.removeEventListener("touchstart", unlock);
      window.removeEventListener("keydown", unlock);
    };
  }, [active, waitingGesture, startPlayback]);

  async function togglePlay() {
    const audio = audioRef.current;
    if (!audio || !available) return;

    if (playing) {
      wantsToPlayRef.current = false;
      setPlaying(false);
      setWaitingGesture(false);
      const pause = () => {
        if (!wantsToPlayRef.current) audio.pause();
      };
      fadeVolume(audio, 0, FADE_OUT_SECONDS, fadeTokenRef).then((finished) => {
        if (finished) pause();
      });
      return;
    }

    wantsToPlayRef.current = true;
    applyVolume(audio, 0);
    await startPlayback();
    if (FADE_IN_SECONDS > 0) {
      fadeVolume(audio, TARGET_VOLUME, FADE_IN_SECONDS, fadeTokenRef);
    } else {
      applyVolume(audio, TARGET_VOLUME);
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
      <audio ref={audioRef} src={siteConfig.musicSrc} preload="auto" loop />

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
            {waitingGesture ? "sentuh untuk musik" : "musik belum tersedia"}
          </span>
        )}
      </motion.div>
    </div>
  );
}