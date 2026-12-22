"use client";

import { useState } from "react";
import { motion } from "framer-motion";
import { PlaceholderChip, StatusChip } from "@/components/ds";

const RECORDED_PAIRS = [
  {
    key: "greeting.morning",
    en: "Good morning! How are you today?",
    mr: "शुभ सकाळ! आज तुम्ही कसे आहात?",
    tokens: [] as string[],
    engine: "argos bridge · 42 ms",
  },
  {
    key: "ai.summary",
    en: "Artificial intelligence is transforming modern technology.",
    mr: "कृत्रिम बुद्धिमत्ता (AI) आधुनिक तंत्रज्ञानात बदल घडवून आणत आहे.",
    tokens: [] as string[],
    engine: "argos bridge · recorded",
  },
  {
    key: "onboarding.welcome",
    en: "Welcome {user}! Run `git pull origin main` or visit https://github.com/docs.",
    mr: "आपले स्वागत आहे {user}! `git pull origin main` चालवा किंवा https://github.com/docs वर जा.",
    tokens: ["{user}", "`git pull origin main`", "https://github.com/docs"],
    engine: "edited Marathi reference · 3/3 tokens kept",
    status: "reviewed" as const,
  },
];

export function BeforeAfterSlider() {
  const [split, setSplit] = useState(36);

  return (
    <motion.div
      initial={{ opacity: 0, y: 16 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.45 }}
      className="editorial-card overflow-hidden rounded-2xl border border-paper-strong bg-paper-card"
    >
      {/* Top editorial bar */}
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-paper-border bg-gradient-to-r from-cobalt-soft via-paper-soft to-saffron-soft px-5 py-3">
        <div className="flex items-center gap-2">
          <span className="rounded bg-saffron px-2 py-0.5 font-mono text-[11px] font-semibold uppercase tracking-wide text-white">
            recorded demo
          </span>
          <span className="text-xs font-medium text-ink">English ↔ Marathi (real recorded outputs)</span>
        </div>
        <div className="flex items-center gap-2 text-xs text-ink-subtle">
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
      </div>

      {/* Relative draggable comparison canvas */}
      <div className="relative select-none">
        {/* Background Layer: Marathi */}
        <div className="divide-y divide-saffron-border/40 bg-gradient-to-br from-[#FDEFE4] to-[#F9DFCA] p-6">
          {RECORDED_PAIRS.map((row) => (
            <div key={row.key} className="py-4 first:pt-0 last:pb-0">
              <div className="mb-1.5 flex items-center justify-between gap-2">
                <span className="font-mono text-[11px] text-ink-subtle">{row.key}</span>
                <div className="flex items-center gap-2">
                  <span className="font-mono text-[10.5px] text-saffron-dark">{row.engine}</span>
                  <StatusChip status={"status" in row && row.status ? row.status : "machine"} />
                </div>
              </div>
              <p className="font-devanagari text-lg font-medium leading-relaxed text-ink">{row.mr}</p>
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
          className="pointer-events-none absolute inset-0 divide-y divide-paper-border bg-paper-card p-6"
          style={{ clipPath: `inset(0 ${100 - split}% 0 0)` }}
        >
          {RECORDED_PAIRS.map((row) => (
            <div key={row.key} className="py-4 first:pt-0 last:pb-0">
              <div className="mb-1.5 flex items-center justify-between gap-2">
                <span className="font-mono text-[11px] text-ink-subtle">{row.key}</span>
                <span className="font-mono text-[10.5px] text-ink-subtle">source · en</span>
              </div>
              <p className="text-lg font-normal leading-relaxed text-ink">{row.en}</p>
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

        {/* Divider line */}
        <div
          className="pointer-events-none absolute bottom-0 top-0 w-0.5 bg-saffron"
          style={{ left: `${split}%` }}
        >
          <span className="absolute left-1/2 top-1/2 -translate-x-1/2 -translate-y-1/2 rounded-full border border-saffron bg-paper-card px-2 py-0.5 font-mono text-[10px] font-semibold text-saffron shadow-sm">
            ⇄
          </span>
        </div>
      </div>
    </motion.div>
  );
}
