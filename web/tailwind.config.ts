import type { Config } from "tailwindcss";

const config: Config = {
  darkMode: "class",
  content: [
    "./app/**/*.{ts,tsx}",
    "./components/**/*.{ts,tsx}",
    "./lib/**/*.{ts,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        paper: {
          DEFAULT: "rgb(var(--paper) / <alpha-value>)",
          soft: "rgb(var(--paper-soft) / <alpha-value>)",
          card: "rgb(var(--paper-card) / <alpha-value>)",
          border: "rgb(var(--paper-border) / <alpha-value>)",
          strong: "rgb(var(--paper-strong) / <alpha-value>)",
        },
        ink: {
          DEFAULT: "rgb(var(--ink) / <alpha-value>)",
          muted: "rgb(var(--ink-muted) / <alpha-value>)",
          subtle: "rgb(var(--ink-subtle) / <alpha-value>)",
        },
        saffron: {
          DEFAULT: "rgb(var(--saffron) / <alpha-value>)",
          dark: "rgb(var(--saffron-dark) / <alpha-value>)",
          soft: "rgb(var(--saffron-soft) / <alpha-value>)",
          border: "rgb(var(--saffron-border) / <alpha-value>)",
        },
        cobalt: {
          DEFAULT: "rgb(var(--cobalt) / <alpha-value>)",
          soft: "rgb(var(--cobalt-soft) / <alpha-value>)",
          border: "rgb(var(--cobalt-border) / <alpha-value>)",
        },
        forest: {
          DEFAULT: "rgb(var(--forest) / <alpha-value>)",
          soft: "rgb(var(--forest-soft) / <alpha-value>)",
          border: "rgb(var(--forest-border) / <alpha-value>)",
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
