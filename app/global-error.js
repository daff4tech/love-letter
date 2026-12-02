"use client";

export default function GlobalError({ reset }) {
  return (
    <html lang="id">
      <body
        style={{
          margin: 0,
          minHeight: "100dvh",
          display: "flex",
          flexDirection: "column",
          alignItems: "center",
          justifyContent: "center",
          background: "#171923",
          color: "#f5f0e8",
          fontFamily: "Georgia, serif",
          textAlign: "center",
          padding: "24px",
        }}
      >
        <h1 style={{ fontSize: "1.6rem", fontWeight: 400 }}>
          Sebentar yaa, ada yang perlu dimuat ulang.
        </h1>
        <p style={{ fontStyle: "italic", opacity: 0.75 }}>
          suratnya tetap aman. coba lagi yaa.
        </p>
        <button
          type="button"
          onClick={() => reset()}
          style={{
            marginTop: "24px",
            minHeight: "50px",
            padding: "0 28px",
            borderRadius: "999px",
            border: "1px solid rgba(198,167,161,0.55)",
            background: "#f5f0e8",
            color: "#171923",
            cursor: "pointer",
          }}
        >
          muat ulang
        </button>
      </body>
    </html>
  );
}