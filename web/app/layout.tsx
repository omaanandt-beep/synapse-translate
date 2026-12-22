import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "SynapseTranslate — Ship your app in Hindi & Marathi. No cloud.",
  description:
    "Local-first developer and document localization studio. Code-safe translation, SQLite translation memory, glossary lock, ICU plurals, QA linter, and AST JSX/TSX hunting.",
  openGraph: {
    title: "SynapseTranslate — Ship your app in Hindi & Marathi. No cloud.",
    description:
      "Local-first localization studio & CLI. Zero telemetry, SQLite TM, Z{i}Z placeholder protection, ICU plurals, and tree-sitter JSX/TSX hunting.",
    type: "website",
    images: [
      {
        url: "/og-image.png",
        width: 1200,
        height: 630,
        alt: "SynapseTranslate — Local-first Hindi & Marathi localization studio",
      },
    ],
  },
  twitter: {
    card: "summary_large_image",
    title: "SynapseTranslate — Ship your app in Hindi & Marathi. No cloud.",
    description:
      "Local-first localization studio & CLI. Zero telemetry, code-safe translation, and real FLORES-200 benchmarks.",
    images: ["/og-image.png"],
  },
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <head>
        <meta name="color-scheme" content="only light" />
        <link rel="preconnect" href="https://fonts.googleapis.com" />
        <link rel="preconnect" href="https://fonts.gstatic.com" crossOrigin="anonymous" />
        <link
          href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600&family=Newsreader:ital,opsz,wght@0,6..72,400;0,6..72,500;0,6..72,600;1,6..72,400&family=Noto+Sans+Devanagari:wght@400;500;600;700&display=swap"
          rel="stylesheet"
        />
      </head>
      <body className="min-h-screen bg-paper font-sans text-ink">
        {children}
      </body>
    </html>
  );
}
