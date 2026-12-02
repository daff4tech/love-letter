"use client";

import { Component } from "react";

export default class ErrorBoundary extends Component {
  constructor(props) {
    super(props);
    this.state = { hasError: false };
  }

  static getDerivedStateFromError() {
    return { hasError: true };
  }

  componentDidCatch(error, info) {
    console.error("[For Adee Luna] terjadi error:", error, info);
  }

  handleReload = () => {
    this.setState({ hasError: false });
    if (typeof window !== "undefined") window.location.reload();
  };

  render() {
    if (!this.state.hasError) return this.props.children;

    return (
      <main className="flex min-h-[100dvh] w-full flex-col items-center justify-center bg-midnight px-6 text-center">
        <p className="font-mono-accent text-[10px] uppercase tracking-[0.3em] text-champagne">
          ada yang tersendat
        </p>
        <h1 className="font-display mt-4 text-2xl text-ivory">
          Sebentar yaa, halamannya perlu dimuat ulang.
        </h1>
        <p className="font-letter mt-3 max-w-[320px] text-xl italic leading-relaxed text-[rgba(245,240,232,0.75)]">
          tenang, suratnya tetap ada dan tidak ke mana-mana.
        </p>
        <button type="button" className="btn-primary mt-8" onClick={this.handleReload}>
          muat ulang
        </button>
      </main>
    );
  }
}