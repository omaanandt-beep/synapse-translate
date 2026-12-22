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
  status: "machine" | "reviewed";
}

const RECORDED_PAIRS: DemoRow[] = [
  {
    key: "greeting.morning",
    en: "Good morning! How are you today?",
    mr: "सुप्रभात. आज कसे आहात?",
    tokens: [],
    engine: "nllb-200 · real offline output",
    status: "machine",
  },
  {
    key: "errors.fileTooBig",
    en: "File is too big. Maximum allowed size is {{maxSize}}.",
    mr: "फाईल खूप मोठी आहे. जास्तीत जास्त परवानगी आकार {{maxSize}} आहे.",
    tokens: ["{{maxSize}}"],
    engine: "nllb-200 · excalidraw en.json",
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
          className="mx-0.5 inline-block rounded border border-saffron-border/80 bg-white/90 px-1.5 py-0.5 align-baseline font-mono text-[12px] font-medium text-ink shadow-[0_1px_0_rgba(0,0,0,0.04)] dark:bg-paper-card"
        >
          {part}
        </span>
      );
    }
    return <span key={idx}>{part}</span>;
  });
}

export function BeforeAfterSlider() {
  const [mode, setMode] = useState<ViewMode>("compare");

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
          <span className="shrink-0 whitespace-nowrap rounded bg-saffron px-2 py-0.5 font-mono text-[11px] font-semibold uppercase tracking-wide text-white">
            recorded demo
          </span>
          <span className="text-xs font-medium text-ink">
            English ↔ Marathi (side-by-side recorded outputs &amp; reference)
          </span>
        </div>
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
                  ? "bg-saffron text-white shadow-sm dark:text-[#171411]"
                  : "text-ink-muted hover:text-ink"
              )}
            >
              {item.label}
            </button>
          ))}
        </div>
      </div>

      {/* Column headers */}
      {mode === "compare" && (
        <div className="hidden grid-cols-2 border-b border-paper-border text-[11px] font-mono uppercase tracking-wider md:grid">
          <div className="border-r border-paper-border bg-paper-card px-5 py-2 text-ink-subtle">
            Source · English (en)
          </div>
          <div className="bg-[#FDEFE4] px-5 py-2 text-saffron-dark dark:bg-[#2A1D15]">
            Target · Marathi (मराठी)
          </div>
        </div>
      )}

      {/* Rows */}
      <div className="divide-y divide-paper-border">
        {RECORDED_PAIRS.map((row) => (
          <div
            key={row.key}
            className={cn(
              "grid",
              mode === "compare" ? "grid-cols-1 md:grid-cols-2" : "grid-cols-1"
            )}
          >
            {/* English Source Column */}
            {(mode === "en" || mode === "compare") && (
              <div
                className={cn(
                  "bg-paper-card p-5",
                  mode === "compare" && "border-b border-paper-border md:border-b-0 md:border-r md:border-saffron/40"
                )}
              >
                <div className="mb-1.5 flex flex-wrap items-center justify-between gap-2">
                  <span className="font-mono text-[11px] text-ink-subtle">{row.key}</span>
                  <span className="font-mono text-[10.5px] text-ink-subtle">source · en</span>
                </div>
                <p className="text-[15px] font-normal leading-relaxed text-ink">
                  {renderWithTokenPills(row.en, row.tokens)}
                </p>
                {row.tokens.length > 0 && (
                  <div className="mt-2.5 flex flex-wrap gap-1.5">
                    {row.tokens.map((tok) => (
                      <PlaceholderChip key={tok} token={tok} matched />
                    ))}
                  </div>
                )}
              </div>
            )}

            {/* Marathi Target Column */}
            {(mode === "mr" || mode === "compare") && (
              <div className="bg-gradient-to-br from-[#FDEFE4] to-[#F9DFCA] p-5 dark:from-[#2A1D15] dark:to-[#221711]">
                <div className="mb-1.5 flex flex-wrap items-center justify-between gap-2">
                  <span className="font-mono text-[11px] text-ink-subtle md:hidden">{row.key}</span>
                  <span className="font-mono text-[10.5px] text-saffron-dark">{row.engine}</span>
                  <StatusChip status={row.status} />
                </div>
                <p className="font-devanagari text-[15px] font-medium leading-relaxed text-ink">
                  {renderWithTokenPills(row.mr, row.tokens)}
                </p>
                {row.tokens.length > 0 && (
                  <div className="mt-2.5 flex flex-wrap gap-1.5">
                    {row.tokens.map((tok) => (
                      <PlaceholderChip key={tok} token={tok} matched />
                    ))}
                  </div>
                )}
              </div>
            )}
          </div>
        ))}
      </div>
    </motion.div>
  );
}
