"use client";

import { useState } from "react";
import { AppShell } from "@/components/AppShell";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { PlaceholderChip, StatusChip, type TMStatus } from "@/components/ds";
import { api, type TranslateResponse } from "@/lib/api";
import { extractPlaceholders } from "@/lib/utils";

const LANGS = [
  ["en", "English"],
  ["hi", "Hindi (हिन्दी)"],
  ["mr", "Marathi (मराठी · Beta)"],
  ["es", "Spanish"],
  ["fr", "French"],
  ["de", "German"],
  ["ru", "Russian"],
  ["ar", "Arabic"],
  ["ja", "Japanese"],
  ["zh", "Chinese"],
];

export default function TranslatePage() {
  const [text, setText] = useState("Welcome {user}! Run `git pull origin main` or visit https://github.com/docs.");
  const [source, setSource] = useState("en");
  const [target, setTarget] = useState("hi");
  const [engine, setEngine] = useState("argos");
  const [preserveCode, setPreserveCode] = useState(true);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<TranslateResponse | null>(null);

  async function runTranslate() {
    if (!text.trim()) return;
    setLoading(true);
    setError(null);
    try {
      const res = await api.translate({
        text,
        source,
        target,
        engine,
        preserve_code: preserveCode,
        use_tm: true,
      });
      setResult(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setLoading(false);
    }
  }

  const srcTokens = extractPlaceholders(text);

  return (
    <AppShell title="Translate" subtitle="Code-safe, TM-backed local translation with live placeholder verification.">
      <div className="grid gap-5 md:grid-cols-2">
        <Card>
          <div className="mb-3 flex items-center justify-between gap-2">
            <label className="font-mono text-[11px] uppercase text-ink-subtle">Source</label>
            <select
              value={source}
              onChange={(e) => setSource(e.target.value)}
              className="rounded-md border border-paper-strong bg-paper px-2.5 py-1 text-xs text-ink"
            >
              {LANGS.map(([code, name]) => (
                <option key={code} value={code}>{name}</option>
              ))}
            </select>
          </div>
          <textarea
            value={text}
            onChange={(e) => setText(e.target.value)}
            rows={7}
            className="w-full rounded-lg border border-paper-border bg-paper p-3 text-sm leading-relaxed text-ink focus:border-saffron focus:outline-none"
            placeholder="Paste UI copy, ICU plurals, or docs..."
          />
          <div className="mt-3 flex flex-wrap items-center justify-between gap-3">
            <label className="flex items-center gap-2 text-xs text-ink-muted">
              <input
                type="checkbox"
                checked={preserveCode}
                onChange={(e) => setPreserveCode(e.target.checked)}
                className="accent-saffron"
              />
              Code &amp; token-safe (`Z&#123;i&#125;Z` anchors)
            </label>
            <div className="flex items-center gap-2">
              <select
                value={engine}
                onChange={(e) => setEngine(e.target.value)}
                className="rounded-md border border-paper-strong bg-paper px-2 py-1 font-mono text-xs text-ink"
              >
                <option value="argos">argos</option>
                <option value="nllb">nllb</option>
                <option value="indictrans2">indictrans2</option>
              </select>
              <Button variant="saffron" onClick={runTranslate} disabled={loading}>
                {loading ? "Translating…" : "Translate"}
              </Button>
            </div>
          </div>
        </Card>

        <Card>
          <div className="mb-3 flex items-center justify-between gap-2">
            <label className="font-mono text-[11px] uppercase text-ink-subtle">Target</label>
            <select
              value={target}
              onChange={(e) => setTarget(e.target.value)}
              className="rounded-md border border-paper-strong bg-paper px-2.5 py-1 text-xs text-ink"
            >
              {LANGS.map(([code, name]) => (
                <option key={code} value={code}>{name}</option>
              ))}
            </select>
          </div>

          {error && (
            <div className="rounded-lg border border-red-300 bg-red-50 p-3 text-xs text-red-800">{error}</div>
          )}

          {!result && !loading && !error && (
            <div className="flex h-44 items-center justify-center rounded-lg border border-dashed border-paper-strong bg-paper-soft/50 text-sm text-ink-subtle">
              Run Translate to inspect output &amp; placeholder QA.
            </div>
          )}

          {loading && (
            <div className="flex h-44 items-center justify-center rounded-lg border border-paper-border bg-paper-soft/50 text-sm text-ink-subtle">
              Translating locally…
            </div>
          )}

          {result && !loading && (
            <>
              <div className="min-h-[11rem] rounded-lg border border-paper-border bg-[#FFF9F3] p-3 font-devanagari text-base leading-relaxed text-ink">
                {result.translation}
              </div>
              <div className="mt-3 flex flex-wrap items-center gap-2">
                <StatusChip status={(result.status as TMStatus) || "machine"} />
                <span className="rounded border border-paper-strong bg-paper-soft px-2 py-0.5 font-mono text-[11px] text-ink-muted">
                  {result.route} · {result.elapsed_ms} ms
                </span>
                <span className="rounded border border-paper-strong bg-paper-soft px-2 py-0.5 font-mono text-[11px] text-ink">
                  QA {result.qa.score} · {result.qa.status}
                </span>
              </div>
              {srcTokens.length > 0 && (
                <div className="mt-3 flex flex-wrap gap-1.5">
                  {srcTokens.map((tok) => (
                    <PlaceholderChip key={tok} token={tok} matched={result.translation.includes(tok)} />
                  ))}
                </div>
              )}
              {result.qa.issues.length > 0 && (
                <ul className="mt-3 list-disc space-y-1 pl-5 text-xs text-red-700">
                  {result.qa.issues.map((iss) => (
                    <li key={iss}>{iss}</li>
                  ))}
                </ul>
              )}
            </>
          )}
        </Card>
      </div>
    </AppShell>
  );
}
