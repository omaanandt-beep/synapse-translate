"use client";

import { useEffect, useRef, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { api } from "@/lib/api";
import { toPseudoLocale } from "@/lib/utils";

const WIDTHS = [
  { label: "Mobile · 320px", px: 320 },
  { label: "Tablet · 768px", px: 768 },
  { label: "Desktop · 1280px", px: 1280 },
];

interface MockStrings {
  title: string;
  cta: string;
  tab1: string;
  tab2: string;
  tab3: string;
  banner: string;
}

const DEFAULT_EN: MockStrings = {
  title: "Review pending translations",
  cta: "Approve & Lock",
  tab1: "Overview",
  tab2: "Localization",
  tab3: "Settings",
  banner: "Welcome {user}! Sync completed with 0 broken placeholders.",
};

function MockViewport({
  label,
  width,
  strings,
}: {
  label: string;
  width: number;
  strings: MockStrings;
}) {
  const containerRef = useRef<HTMLDivElement>(null);
  const [overflows, setOverflows] = useState<string[]>([]);

  useEffect(() => {
    const root = containerRef.current;
    if (!root) return;
    const found: string[] = [];
    root.querySelectorAll<HTMLElement>("[data-stress-label]").forEach((el) => {
      if (el.scrollWidth > el.clientWidth + 1) {
        found.push(el.dataset.stressLabel ?? "element");
      }
    });
    setOverflows(found);
  }, [strings, width]);

  return (
    <Card className="overflow-x-auto">
      <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
        <span className="font-mono text-xs font-medium text-ink">{label}</span>
        {overflows.length > 0 ? (
          <span className="rounded-full border border-red-300 bg-red-50 px-2.5 py-0.5 font-mono text-[11px] font-semibold text-red-700">
            Overflow detected: {overflows.join(", ")}
          </span>
        ) : (
          <span className="rounded-full border border-emerald-200 bg-emerald-50 px-2.5 py-0.5 font-mono text-[11px] text-emerald-800">
            No overflow
          </span>
        )}
      </div>

      <div
        ref={containerRef}
        style={{ width }}
        className="max-w-full rounded-xl border border-paper-strong bg-paper p-4 transition-all"
      >
        <div className="flex items-center justify-between gap-2 border-b border-paper-border pb-3">
          <h3 data-stress-label="header-title" className="truncate font-devanagari text-base font-semibold text-ink">
            {strings.title}
          </h3>
          <button
            data-stress-label="primary-cta"
            className="max-w-[130px] shrink-0 overflow-hidden whitespace-nowrap rounded-lg bg-saffron px-3 py-1.5 font-devanagari text-xs font-medium text-white"
          >
            {strings.cta}
          </button>
        </div>
        <div className="mt-3 flex gap-2 border-b border-paper-border pb-2">
          <span data-stress-label="tab-1" className="max-w-[84px] overflow-hidden whitespace-nowrap rounded bg-paper-soft px-2 py-1 font-devanagari text-xs text-ink">
            {strings.tab1}
          </span>
          <span data-stress-label="tab-2" className="max-w-[84px] overflow-hidden whitespace-nowrap rounded bg-paper-soft px-2 py-1 font-devanagari text-xs text-ink">
            {strings.tab2}
          </span>
          <span data-stress-label="tab-3" className="max-w-[84px] overflow-hidden whitespace-nowrap rounded bg-paper-soft px-2 py-1 font-devanagari text-xs text-ink">
            {strings.tab3}
          </span>
        </div>
        <p data-stress-label="banner" className="mt-3 overflow-hidden whitespace-nowrap text-ellipsis font-devanagari text-xs text-ink-muted">
          {strings.banner}
        </p>
      </div>
    </Card>
  );
}

export default function PreviewPage() {
  const [mode, setMode] = useState<"en" | "pseudo" | "live">("pseudo");
  const [targetLang, setTargetLang] = useState("mr");
  const [liveStrings, setLiveStrings] = useState<MockStrings | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const pseudoStrings: MockStrings = {
    title: toPseudoLocale(DEFAULT_EN.title),
    cta: toPseudoLocale(DEFAULT_EN.cta),
    tab1: toPseudoLocale(DEFAULT_EN.tab1),
    tab2: toPseudoLocale(DEFAULT_EN.tab2),
    tab3: toPseudoLocale(DEFAULT_EN.tab3),
    banner: toPseudoLocale(DEFAULT_EN.banner),
  };

  async function translateMockUI() {
    setLoading(true);
    setError(null);
    try {
      const entries = Object.entries(DEFAULT_EN);
      const translated = await Promise.all(
        entries.map(async ([k, v]) => {
          const r = await api.translate({ text: v, source: "en", target: targetLang, preserve_code: true, use_tm: true });
          return [k, r.translation] as const;
        })
      );
      setLiveStrings(Object.fromEntries(translated) as unknown as MockStrings);
      setMode("live");
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setLoading(false);
    }
  }

  const activeStrings = mode === "en" ? DEFAULT_EN : mode === "live" && liveStrings ? liveStrings : pseudoStrings;

  return (
    <AppShell
      title="Layout Stress Preview"
      subtitle="Programmatic overflow detection across 320px, 768px, and 1280px with pseudo-locale & live target text."
    >
      <div className="mb-6 flex flex-wrap items-center gap-2">
        <Button variant={mode === "en" ? "default" : "outline"} size="sm" onClick={() => setMode("en")}>
          English Source
        </Button>
        <Button variant={mode === "pseudo" ? "saffron" : "outline"} size="sm" onClick={() => setMode("pseudo")}>
          Pseudo-Locale (+35%)
        </Button>
        <select
          value={targetLang}
          onChange={(e) => setTargetLang(e.target.value)}
          className="rounded-lg border border-paper-strong bg-paper-card px-2.5 py-1.5 font-mono text-xs"
        >
          <option value="mr">mr (Marathi)</option>
          <option value="hi">hi (Hindi)</option>
          <option value="de">de (German)</option>
          <option value="es">es (Spanish)</option>
        </select>
        <Button variant={mode === "live" ? "default" : "outline"} size="sm" onClick={translateMockUI} disabled={loading}>
          {loading ? "Translating…" : "Load Live Translation"}
        </Button>
      </div>

      {error && <div className="mb-4 rounded-xl border border-red-300 bg-red-50 p-4 text-sm text-red-800">{error}</div>}

      <div className="space-y-5">
        {WIDTHS.map((w) => (
          <MockViewport key={w.px} label={w.label} width={w.px} strings={activeStrings} />
        ))}
      </div>
    </AppShell>
  );
}
