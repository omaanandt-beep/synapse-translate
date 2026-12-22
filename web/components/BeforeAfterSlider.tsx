"use client";

import { useState, type ReactNode } from "react";
import { motion } from "framer-motion";
import { PlaceholderChip, StatusChip } from "@/components/ds";
import { cn } from "@/lib/utils";

type ViewMode = "en" | "compare" | "mr";

interface DemoRow {
  key: string;
  en: string;
  mr: string;
  tokens: string[];
  engine: string;
  status?: "machine" | "reviewed";
}

const RECORDED_PAIRS: DemoRow[] = [
  {
    key: "greeting.morning",
    en: "Good morning! How are you today?",
    mr: "शुभ सकाळ! आज तुम्ही कसे आहात?",
    tokens: [],
    engine: "argos bridge · 42 ms",
    status: "machine",
  },
  {
    key: "ai.summary",
    en: "Artificial intelligence is transforming modern technology.",
    mr: "कृत्रिम बुद्धिमत्ता (AI) आधुनिक तंत्रज्ञानात बदल घडवून आणत आहे.",
    tokens: [],
    engine: "argos bridge · recorded",
    status: "machine",
  },
  {
    key: "onboarding.welcome",
    en: "Welcome {user}! Run `git pull origin main` or visit https://github.com/docs.",
    mr: "आपले स्वागत आहे {user}! `git pull origin main` चालवा किंवा https://github.com/docs वर जा.",
    tokens: ["{user}", "`git pull origin main`", "https://github.com/docs"],
    engine: "edited Marathi reference · 3/3 tokens kept",
    status: "reviewed",
  },
];

function renderWithTokenPills(text: string, tokens: string[]): ReactNode {
  if (tokens.length === 0) return text;
  const escaped = tokens.map((t) => t.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"));
  const re = new RegExp(`(${escaped.join("|")})`, "g");
  const parts = text.split(re);
  return parts.map((part, idx) => {
    if (tokens.includes(part)) {
      return (
        <span
          key={`${part}-${idx}`}
          className="mx-0.5 inline-block rounded border border-saffron-border/80 bg-white/80 px-1.5 py-0.5 align-baseline font-mono text-[12px] font-medium text-ink shadow-[0_1px_0_rgba(0,0,0,0.04)]"
        >
          {part}
        </span>
      );
    }
    return <span key={idx}>{part}</span>;
  });
}

export function BeforeAfterSlider() {
  const [split, setSplit] = useState(42);
  const [mode, setMode] = useState<ViewMode>("compare");

  const effectiveSplit = mode === "en" ? 100 : mode === "mr" ? 0 : split;

  return (
    <motion.div
      initial={{ opacity: 0, y: 16 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.45 }}
      className="editorial-card overflow-hidden rounded-2xl border border-paper-strong bg-paper-card"
    >
      {/* Top editorial bar */}
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-paper-border bg-gradient-to-r from-cobalt-soft via-paper-soft to-saffron-soft px-5 py-3">
        <div className="flex items-center gap-2">
          <span className="rounded bg-saffron px-2 py-0.5 font-mono text-[11px] font-semibold uppercase tracking-wide text-white">
            recorded demo
          </span>
          <span className="text-xs font-medium text-ink">
            English ↔ Marathi (recorded outputs &amp; reference)
          </span>
        </div>
        {mode === "compare" && (
          <div className="hidden items-center gap-2 text-xs text-ink-subtle sm:flex">
            <span>EN</span>
            <input
              type="range"
              min={15}
              max={85}
              value={split}
              onChange={(e) => setSplit(Number(e.target.value))}
              aria-label="Drag to compare English and Marathi"
              className="h-1.5 w-28 cursor-ew-resize accent-saffron"
            />
            <span className="font-devanagari">मराठी</span>
          </div>
        )}
      </div>

      {/* Relative comparison canvas */}
      <div className="relative select-none">
        {/* Background Layer: Marathi */}
        <div className="divide-y divide-saffron-border/40 bg-gradient-to-br from-[#FDEFE4] to-[#F9DFCA] p-5 sm:p-6">
          {RECORDED_PAIRS.map((row) => (
            <div key={row.key} className="py-4 first:pt-0 last:pb-0">
              <div className="mb-1.5 flex flex-wrap items-center justify-between gap-2">
                <span className="font-mono text-[11px] text-ink-subtle">{row.key}</span>
                <div className="flex items-center gap-2">
                  <span className="font-mono text-[10.5px] text-saffron-dark">{row.engine}</span>
                  <StatusChip status={row.status ?? "machine"} />
                </div>
              </div>
              <p className="font-devanagari text-[15px] font-medium leading-relaxed text-ink sm:text-base">
                {renderWithTokenPills(row.mr, row.tokens)}
              </p>
              {row.tokens.length > 0 && (
                <div className="mt-2 flex flex-wrap gap-1.5">
                  {row.tokens.map((tok) => (
                    <PlaceholderChip key={tok} token={tok} matched />
                  ))}
                </div>
              )}
            </div>
          ))}
        </div>

        {/* Clipped Foreground Layer: English */}
        <div
          className="pointer-events-none absolute inset-0 divide-y divide-paper-border bg-paper-card p-5 transition-[clip-path] duration-200 sm:p-6"
          style={{ clipPath: `inset(0 ${100 - effectiveSplit}% 0 0)` }}
        >
          {RECORDED_PAIRS.map((row) => (
            <div key={row.key} className="py-4 first:pt-0 last:pb-0">
              <div className="mb-1.5 flex flex-wrap items-center justify-between gap-2">
                <span className="font-mono text-[11px] text-ink-subtle">{row.key}</span>
                <span className="font-mono text-[10.5px] text-ink-subtle">source · en</span>
              </div>
              <p className="text-[15px] font-normal leading-relaxed text-ink sm:text-base">
                {renderWithTokenPills(row.en, row.tokens)}
              </p>
              {row.tokens.length > 0 && (
                <div className="mt-2 flex flex-wrap gap-1.5">
                  {row.tokens.map((tok) => (
                    <PlaceholderChip key={tok} token={tok} matched />
                  ))}
                </div>
              )}
            </div>
          ))}
        </div>

        {/* Divider line (only in compare mode) */}
        {mode === "compare" && (
          <div
            className="pointer-events-none absolute bottom-0 top-0 w-0.5 bg-saffron"
            style={{ left: `${split}%` }}
          >
            <span className="absolute left-1/2 top-1/2 -translate-x-1/2 -translate-y-1/2 rounded-full border border-saffron bg-paper-card px-2 py-0.5 font-mono text-[10px] font-semibold text-saffron shadow-sm">
              ⇄
            </span>
          </div>
        )}
      </div>

      {/* Bottom mobile-friendly view toggle bar */}
      <div className="flex flex-wrap items-center justify-between gap-2 border-t border-paper-border bg-paper-soft/60 px-5 py-2.5">
        <span className="text-[11px] text-ink-subtle">
          Tap to switch view (or drag slider in Compare mode)
        </span>
        <div
          role="tablist"
          aria-label="Comparison view mode"
          className="inline-flex rounded-lg border border-paper-strong bg-paper-card p-0.5"
        >
          {(
            [
              { id: "en", label: "EN" },
              { id: "compare", label: "Compare" },
              { id: "mr", label: "मराठी" },
            ] as const
          ).map((item) => (
            <button
              key={item.id}
              type="button"
              role="tab"
              aria-selected={mode === item.id}
              onClick={() => setMode(item.id)}
              className={cn(
                "rounded-md px-3 py-1 text-xs font-medium transition-colors",
                item.id === "mr" && "font-devanagari",
                mode === item.id
                  ? "bg-saffron text-white shadow-sm"
                  : "text-ink-muted hover:text-ink"
              )}
            >
              {item.label}
            </button>
          ))}
        </div>
      </div>
    </motion.div>
  );
}
