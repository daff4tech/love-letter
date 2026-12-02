"use client";

import { useCallback, useState } from "react";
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
  const [musicSignal, setMusicSignal] = useState(0);

  useDocumentScroll(stage);

  // Halaman password sengaja selalu menjadi gerbang pertama setiap kali
  // website dibuka atau di-refresh. Session tidak lagi melompat langsung
  // ke mini game supaya Adee selalu melihat halaman pembuka dulu.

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