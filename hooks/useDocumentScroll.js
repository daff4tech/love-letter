"use client";

import { useEffect } from "react";

// Memastikan halaman selalu bisa digulir setelah setiap perpindahan tahap.
// Beberapa browser mobile menyimpan posisi scroll atau mengunci body ketika
// konten diganti; hook ini membersihkannya tanpa mematikan scroll global.
export function useDocumentScroll(dependency) {
  useEffect(() => {
    if (typeof window === "undefined") return;

    const html = document.documentElement;
    const body = document.body;

    html.style.removeProperty("overflow");
    html.style.removeProperty("overflow-y");
    html.style.removeProperty("position");
    html.style.removeProperty("height");
    body.style.removeProperty("overflow");
    body.style.removeProperty("overflow-y");
    body.style.removeProperty("position");
    body.style.removeProperty("height");

    const frame = window.requestAnimationFrame(() => {
      window.scrollTo(0, 0);
    });

    return () => window.cancelAnimationFrame(frame);
  }, [dependency]);
}