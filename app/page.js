"use client";

import { useCallback, useEffect, useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import PasswordGate from "@/components/PasswordGate";
import StarGame from "@/components/StarGame";
import Envelope from "@/components/Envelope";
import Letter from "@/components/Letter";
import FinalScreen from "@/components/FinalScreen";
import MusicPlayer from "@/components/MusicPlayer";
import { usePrefersReducedMotion } from "@/hooks/usePrefersReducedMotion";

const STAGES = {
  gate: "gate",
  game: "game",
  envelope: "envelope",
  letter: "letter",
  final: "final",
};

export default function Home() {
  const reduced = usePrefersReducedMotion();
  const [stage, setStage] = useState(STAGES.gate);
  const [checkingSession, setCheckingSession] = useState(true);

  useEffect(() => {
    let cancelled = false;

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
        if (!cancelled) setCheckingSession(false);
      }
    }

    checkSession();
    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    window.scrollTo({ top: 0, behavior: "instant" });
  }, [stage]);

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
          animate={reduced ? { opacity: 0.8 } : { opacity: [0.25, 1, 0.25], scale: [0.85, 1.15, 0.85] }}
          transition={{ duration: 2, repeat: Infinity, ease: "easeInOut" }}
          aria-label="Memuat"
        />
      </main>
    );
  }

  return (
    <main className="relative min-h-[100dvh] w-full overflow-x-hidden">
      <AnimatePresence mode="wait">
        <motion.div
          key={stage}
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          transition={{ duration: reduced ? 0.15 : 0.55, ease: "easeInOut" }}
        >
          {stage === STAGES.gate && <PasswordGate onUnlocked={goTo(STAGES.game)} />}
          {stage === STAGES.game && <StarGame onComplete={goTo(STAGES.envelope)} />}
          {stage === STAGES.envelope && <Envelope onOpen={goTo(STAGES.letter)} />}
          {stage === STAGES.letter && <Letter onFinish={goTo(STAGES.final)} />}
          {stage === STAGES.final && <FinalScreen onRestart={handleRestart} />}
        </motion.div>
      </AnimatePresence>

      <MusicPlayer active={stage !== STAGES.gate} />
    </main>
  );
}