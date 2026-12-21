import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./app/**/*.{ts,tsx}",
    "./components/**/*.{ts,tsx}",
    "./lib/**/*.{ts,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        paper: {
          DEFAULT: "#FAF7F2",
          soft: "#F3EFE8",
          card: "#FFFDF9",
          border: "#E6E0D6",
          strong: "#D4CBBC",
        },
        ink: {
          DEFAULT: "#161412",
          muted: "#575049",
          subtle: "#7A7269",
        },
        saffron: {
          DEFAULT: "#D95D14",
          dark: "#B54A0D",
          soft: "#FDECE1",
          border: "#F4C3A2",
        },
      },
      fontFamily: {
        serif: ["var(--font-serif)", "Georgia", "serif"],
        sans: ["var(--font-inter)", "var(--font-devanagari)", "system-ui", "sans-serif"],
        devanagari: ["var(--font-devanagari)", "var(--font-inter)", "sans-serif"],
        mono: ["var(--font-mono)", "ui-monospace", "monospace"],
      },
    },
  },
  plugins: [],
};

export default config;
