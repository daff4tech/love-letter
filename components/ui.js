"use client";

import { motion } from "framer-motion";

export function FadeIn({ children, delay = 0, y = 14, className = "", duration = 0.7 }) {
  return (
    <motion.div
      className={className}
      initial={{ opacity: 0, y }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration, delay, ease: [0.22, 0.61, 0.36, 1] }}
    >
      {children}
    </motion.div>
  );
}

export function PrimaryButton({ children, className = "", ...props }) {
  return (
    <motion.button
      type="button"
      className={`btn-primary ${className}`}
      whileTap={{ scale: 0.96 }}
      whileHover={{ y: -1 }}
      transition={{ type: "spring", stiffness: 380, damping: 22 }}
      {...props}
    >
      {children}
    </motion.button>
  );
}

export function GhostButton({ children, className = "", ...props }) {
  return (
    <motion.button
      type="button"
      className={`btn-ghost ${className}`}
      whileTap={{ scale: 0.96 }}
      {...props}
    >
      {children}
    </motion.button>
  );
}