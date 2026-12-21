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
          DEFAULT: "#F3ECE0",
          soft: "#EAE0D0",
          card: "#FFFDF9",
          border: "#DDD1BE",
          strong: "#CBBBA3",
        },
        ink: {
          DEFAULT: "#171411",
          muted: "#4F463E",
          subtle: "#70655B",
        },
        saffron: {
          DEFAULT: "#D95D14",
          dark: "#B54A0D",
          soft: "#FDE7D7",
          border: "#EFA97B",
        },
        cobalt: {
          DEFAULT: "#1E3A5F",
          soft: "#E7EEF6",
          border: "#B8CBE0",
        },
        forest: {
          DEFAULT: "#1B6B50",
          soft: "#E3F2EC",
          border: "#A9D5C4",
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
