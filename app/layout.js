// Subset latin cukup untuk Bahasa Indonesia dan membuat muatan lebih ringan.
import "@fontsource/playfair-display/latin-400.css";
import "@fontsource/playfair-display/latin-500.css";
import "@fontsource/playfair-display/latin-600.css";
import "@fontsource/cormorant-garamond/latin-400.css";
import "@fontsource/cormorant-garamond/latin-500.css";
import "@fontsource/cormorant-garamond/latin-600.css";
import "@fontsource/inter/latin-400.css";
import "@fontsource/inter/latin-500.css";
import "@fontsource/inter/latin-600.css";
import "./globals.css";
import { siteConfig } from "@/lib/config";

export const metadata = {
  title: "For Adee Luna — A little place, made just for you.",
  description:
    "Sebuah tempat kecil yang dibuat dengan sepenuh hati untuk Adee Luna.",
  applicationName: siteConfig.title,
  robots: { index: false, follow: false },
  icons: { icon: "/favicon.ico" },
};

export const viewport = {
  width: "device-width",
  initialScale: 1,
  viewportFit: "cover",
  themeColor: "#171923",
};

export default function RootLayout({ children }) {
  return (
    <html lang="id">
      <body>{children}</body>
    </html>
  );
}