"use client";

import { useCallback, useEffect, useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import PasswordGate from "@/components/PasswordGate";
import StarGame from "@/components/StarGame";
import Envelope from "@/components/Envelope";
import Letter from "@/components/Letter";
import FinalScreen from "@/components/FinalScreen";
import MusicPlayer from "@/components/MusicPlayer";
import ErrorBoundary from "@/components/ErrorBoundary";
import { usePrefersReducedMotion } from "@/hooks/usePrefersReducedMotion";
import { useDocumentScroll } from "@/hooks/useDocumentScroll";

const STAGES = {
  gate: "gate",
  game: "game",
  envelope: "envelope",
  letter: "letter",
  final: "final",
};

function StageContent({ stage, onUnlocked, onGameComplete, onEnvelopeOpen, onLetterFinish, onRestart }) {
  if (stage === STAGES.game) return <StarGame onComplete={onGameComplete} />;
  if (stage === STAGES.envelope) return <Envelope onOpen={onEnvelopeOpen} />;
  if (stage === STAGES.letter) return <Letter onFinish={onLetterFinish} />;
  if (stage === STAGES.final) return <FinalScreen onRestart={onRestart} />;
  return <PasswordGate onUnlocked={onUnlocked} />;
}

export default function Home() {
  const reduced = usePrefersReducedMotion();
  const [stage, setStage] = useState(STAGES.gate);
  const [checkingSession, setCheckingSession] = useState(true);
  const [musicSignal, setMusicSignal] = useState(0);

  useDocumentScroll(stage);

  useEffect(() => {
    let cancelled = false;
    let finished = false;

    // Jika API sesi lambat/bermasalah, gerbang password tetap muncul.
    const fallback = setTimeout(() => {
      if (!finished && !cancelled) {
        finished = true;
        setCheckingSession(false);
      }
    }, 3500);

    async function checkSession() {
      try {
        const response = await fetch("/api/session", { cache: "no-store" });
        const data = await response.json();
        if (!cancelled && data.unlocked) {
          setStage(STAGES.game);
        }
      } catch {
        // Biarkan pengguna masuk lewat password.
      } finally {
        if (!cancelled) {
          finished = true;
          setCheckingSession(false);
        }
      }
    }

    checkSession();
    return () => {
      cancelled = true;
      clearTimeout(fallback);
    };
  }, []);

  // Begitu password benar dan tombol "Buka" ditekan, musik mulai dari
  // gestur pengguna tersebut (paling andal untuk autoplay di HP).
  const handleUnlocked = useCallback(() => {
    setMusicSignal((value) => value + 1);
    setStage(STAGES.game);
  }, []);

  const handleRestart = useCallback(async () => {
    try {
      await fetch("/api/session", { method: "DELETE" });
    } catch {
      // abaikan
    }
    setStage(STAGES.gate);
  }, []);

  const goTo = useCallback((next) => () => setStage(next), []);

  if (checkingSession) {
    return (
      <main className="flex min-h-[100dvh] items-center justify-center sky-glow">
        <motion.div
          className="h-2.5 w-2.5 rounded-full bg-champagne"
          animate={
            reduced
              ? { opacity: 0.8 }
              : { opacity: [0.25, 1, 0.25], scale: [0.85, 1.15, 0.85] }
          }
          transition={{ duration: 2, repeat: Infinity, ease: "easeInOut" }}
          aria-label="Memuat"
        />
      </main>
    );
  }

  return (
    <ErrorBoundary>
      <main className="relative min-h-[100dvh] w-full">
        <AnimatePresence mode="wait" initial={false}>
          <motion.div
            key={stage}
            className="page-scroll"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            transition={{
              duration: reduced ? 0.12 : 0.45,
              ease: "easeInOut",
            }}
          >
            <StageContent
              stage={stage}
              onUnlocked={handleUnlocked}
              onGameComplete={goTo(STAGES.envelope)}
              onEnvelopeOpen={goTo(STAGES.letter)}
              onLetterFinish={goTo(STAGES.final)}
              onRestart={handleRestart}
            />
          </motion.div>
        </AnimatePresence>

        <MusicPlayer active={stage !== STAGES.gate} playSignal={musicSignal} />
      </main>
    </ErrorBoundary>
  );
}