"use client";

import { useMemo, useState, type ChangeEvent } from "react";
import Link from "next/link";
import { SiteNav } from "@/components/SiteNav";
import {
  BROKEN_EXAMPLE_SOURCE,
  BROKEN_EXAMPLE_TARGET,
  buildFixPrompt,
  checkTranslations,
  parseJsonInput,
  type CheckReport,
  type TargetLang,
} from "@/lib/check";
import { cn } from "@/lib/utils";
import { AlertCircle, AlertTriangle, ArrowLeft, Check, CheckCircle2, Copy, ShieldCheck, Upload } from "lucide-react";

type FilterMode = "all" | "error" | "warning";

export default function TranslationCheckerPage() {
  const [targetLang, setTargetLang] = useState<TargetLang>("hi");
  const [sourceRaw, setSourceRaw] = useState("");
  const [targetRaw, setTargetRaw] = useState("");
  const [parseError, setParseError] = useState<string | null>(null);
  const [report, setReport] = useState<CheckReport | null>(null);
  const [filter, setFilter] = useState<FilterMode>("all");
  const [copiedPrompt, setCopiedPrompt] = useState(false);

  function handleFileUpload(side: "source" | "target") {
    return (e: ChangeEvent<HTMLInputElement>) => {
      const file = e.target.files?.[0];
      if (!file) return;
      const reader = new FileReader();
      reader.onload = () => {
        const text = typeof reader.result === "string" ? reader.result : "";
        if (side === "source") setSourceRaw(text);
        else setTargetRaw(text);
        setParseError(null);
      };
      reader.onerror = () => {
        setParseError(`Could not read file "${file.name}".`);
      };
      reader.readAsText(file, "utf-8");
      e.target.value = "";
    };
  }

  function runCheck(nextSource = sourceRaw, nextTarget = targetRaw, nextLang = targetLang) {
    const srcParsed = parseJsonInput(nextSource, "Source JSON (en.json)");
    if (!srcParsed.ok) {
      setParseError(srcParsed.error);
      setReport(null);
      return;
    }
    const tgtParsed = parseJsonInput(nextTarget, `Target JSON (${nextLang}.json)`);
    if (!tgtParsed.ok) {
      setParseError(tgtParsed.error);
      setReport(null);
      return;
    }
    setParseError(null);
    setFilter("all");
    setReport(checkTranslations(srcParsed.data, tgtParsed.data, nextLang));
  }

  function handleLoadBrokenExample() {
    const src = BROKEN_EXAMPLE_SOURCE;
    const tgt = BROKEN_EXAMPLE_TARGET[targetLang];
    setSourceRaw(src);
    setTargetRaw(tgt);
    runCheck(src, tgt, targetLang);
  }

  function handleLangChange(next: TargetLang) {
    setTargetLang(next);
    if (sourceRaw.trim() && targetRaw.trim()) {
      const srcParsed = parseJsonInput(sourceRaw, "Source JSON");
      const tgtParsed = parseJsonInput(targetRaw, "Target JSON");
      if (srcParsed.ok && tgtParsed.ok) {
        setReport(checkTranslations(srcParsed.data, tgtParsed.data, next));
      }
    }
  }

  const filteredIssues = useMemo(() => {
    if (!report) return [];
    if (filter === "all") return report.issues;
    return report.issues.filter((i) => i.severity === filter);
  }, [report, filter]);

  const fixPrompt = useMemo(() => {
    if (!report || report.errors === 0) return "";
    return buildFixPrompt(report, targetLang);
  }, [report, targetLang]);

  async function handleCopyPrompt() {
    if (!fixPrompt) return;
    try {
      await navigator.clipboard.writeText(fixPrompt);
      setCopiedPrompt(true);
      setTimeout(() => setCopiedPrompt(false), 2000);
    } catch {
      const ta = document.createElement("textarea");
      ta.value = fixPrompt;
      ta.style.position = "fixed";
      ta.style.opacity = "0";
      document.body.appendChild(ta);
      ta.select();
      try {
        document.execCommand("copy");
        setCopiedPrompt(true);
        setTimeout(() => setCopiedPrompt(false), 2000);
      } finally {
        document.body.removeChild(ta);
      }
    }
  }

  return (
    <div className="min-h-screen bg-paper text-ink">
      <SiteNav />

      <main className="mx-auto max-w-6xl px-4 py-10 sm:px-6 sm:py-14">
        {/* Header */}
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="max-w-3xl">
            <p className="inline-flex items-center gap-2 rounded-full border border-forest-border bg-forest-soft px-3 py-1 font-mono text-[11px] uppercase tracking-wider text-forest">
              <ShieldCheck className="h-3.5 w-3.5" aria-hidden="true" />
              100% browser-only · zero uploads
            </p>
            <h1 className="mt-4 font-serif text-4xl font-medium tracking-tight text-ink sm:text-5xl">
              AI Translation Checker
            </h1>
            <p className="mt-3 text-base leading-relaxed text-ink-muted">
              Paste or upload your <span className="font-mono text-sm text-ink">en.json</span> and translated{" "}
              <span className="font-mono text-sm text-ink">hi.json</span> /{" "}
              <span className="font-mono text-sm text-ink">mr.json</span> to catch missing keys, broken placeholders,
              HTML tags, printf specifiers, ICU plural bugs, and UI length overflow — entirely in your browser.
            </p>
          </div>
          <Link
            href="/"
            className="inline-flex shrink-0 items-center gap-1.5 rounded-lg border border-paper-strong bg-paper-card px-3 py-1.5 text-xs font-medium text-ink transition-colors hover:border-saffron/60 hover:text-saffron"
          >
            <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
            Back to Home
          </Link>
        </div>

        {/* Controls */}
        <div className="mt-8 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-paper-border bg-paper-card p-4 editorial-card">
          <div className="flex flex-wrap items-center gap-3">
            <label htmlFor="target-lang" className="text-xs font-medium uppercase tracking-wider text-ink-subtle">
              Target language
            </label>
            <select
              id="target-lang"
              value={targetLang}
              onChange={(e) => handleLangChange(e.target.value as TargetLang)}
              className="rounded-lg border border-paper-strong bg-paper px-3 py-1.5 text-sm font-medium text-ink focus:border-saffron focus:outline-none"
            >
              <option value="hi">Hindi (हिन्दी · hi.json)</option>
              <option value="mr">Marathi (मराठी · mr.json)</option>
            </select>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              onClick={handleLoadBrokenExample}
              className="rounded-lg border border-cobalt-border bg-cobalt-soft px-3.5 py-2 text-xs font-medium text-cobalt transition-colors hover:bg-cobalt hover:text-white"
            >
              Try a broken example
            </button>
            <button
              type="button"
              onClick={() => runCheck()}
              className="rounded-lg bg-saffron px-5 py-2 text-sm font-medium text-white shadow-sm transition-colors hover:bg-saffron-dark dark:text-[#171411]"
            >
              Check
            </button>
          </div>
        </div>

        {/* Input boxes */}
        <div className="mt-5 grid gap-5 md:grid-cols-2">
          <div className="min-w-0 rounded-xl border border-paper-border bg-paper-card p-4 editorial-card">
            <div className="mb-2 flex items-center justify-between gap-2">
              <label htmlFor="source-json" className="font-mono text-xs font-semibold text-ink">
                en.json (source)
              </label>
              <label className="inline-flex cursor-pointer items-center gap-1.5 rounded-md border border-paper-strong bg-paper-soft px-2.5 py-1 text-xs font-medium text-ink transition-colors hover:border-saffron/60 hover:text-saffron">
                <Upload className="h-3.5 w-3.5" aria-hidden="true" />
                Upload JSON
                <input
                  type="file"
                  accept=".json,application/json"
                  onChange={handleFileUpload("source")}
                  className="sr-only"
                />
              </label>
            </div>
            <textarea
              id="source-json"
              value={sourceRaw}
              onChange={(e) => setSourceRaw(e.target.value)}
              placeholder={'{\n  "welcome": "Hello {name}! 50% discount"\n}'}
              rows={12}
              spellCheck={false}
              className="w-full rounded-lg border border-paper-border bg-paper p-3 font-mono text-xs leading-relaxed text-ink placeholder:text-ink-subtle focus:border-saffron focus:outline-none"
            />
          </div>

          <div className="min-w-0 rounded-xl border border-paper-border bg-paper-card p-4 editorial-card">
            <div className="mb-2 flex items-center justify-between gap-2">
              <label htmlFor="target-json" className="font-mono text-xs font-semibold text-ink">
                {targetLang}.json (translated)
              </label>
              <label className="inline-flex cursor-pointer items-center gap-1.5 rounded-md border border-paper-strong bg-paper-soft px-2.5 py-1 text-xs font-medium text-ink transition-colors hover:border-saffron/60 hover:text-saffron">
                <Upload className="h-3.5 w-3.5" aria-hidden="true" />
                Upload JSON
                <input
                  type="file"
                  accept=".json,application/json"
                  onChange={handleFileUpload("target")}
                  className="sr-only"
                />
              </label>
            </div>
            <textarea
              id="target-json"
              value={targetRaw}
              onChange={(e) => setTargetRaw(e.target.value)}
              placeholder={
                targetLang === "mr"
                  ? '{\n  "welcome": "नमस्कार {name}! 50% सूट"\n}'
                  : '{\n  "welcome": "नमस्ते {name}! 50% छूट"\n}'
              }
              rows={12}
              spellCheck={false}
              className="w-full rounded-lg border border-paper-border bg-paper p-3 font-mono text-xs leading-relaxed text-ink placeholder:text-ink-subtle focus:border-saffron focus:outline-none"
            />
          </div>
        </div>

        {/* Parse error banner */}
        {parseError && (
          <div
            role="alert"
            className="mt-5 flex items-start gap-2.5 rounded-xl border border-red-300 bg-red-50 px-4 py-3 text-sm text-red-800 dark:border-red-900 dark:bg-red-950/40 dark:text-red-200"
          >
            <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
            <span>{parseError}</span>
          </div>
        )}

        {/* Report */}
        {report && (
          <section className="mt-8 space-y-6">
            {/* Summary cards */}
            <div className="grid grid-cols-2 gap-3 sm:grid-cols-4 sm:gap-4">
              <div className="rounded-xl border border-paper-border bg-paper-card p-4 editorial-card">
                <p className="font-mono text-[11px] uppercase tracking-wider text-ink-subtle">Total Keys</p>
                <p className="mt-1 font-serif text-3xl font-medium text-ink">{report.total}</p>
              </div>
              <div className="rounded-xl border border-forest-border bg-forest-soft p-4">
                <p className="font-mono text-[11px] uppercase tracking-wider text-forest">Passed</p>
                <p className="mt-1 font-serif text-3xl font-medium text-forest">{report.passed}</p>
              </div>
              <div className="rounded-xl border border-red-300/80 bg-red-50 p-4 dark:border-red-900/70 dark:bg-red-950/30">
                <p className="font-mono text-[11px] uppercase tracking-wider text-red-700 dark:text-red-400">Errors</p>
                <p className="mt-1 font-serif text-3xl font-medium text-red-700 dark:text-red-300">{report.errors}</p>
              </div>
              <div className="rounded-xl border border-amber-300/80 bg-amber-50 p-4 dark:border-amber-900/70 dark:bg-amber-950/30">
                <p className="font-mono text-[11px] uppercase tracking-wider text-amber-800 dark:text-amber-300">
                  Warnings
                </p>
                <p className="mt-1 font-serif text-3xl font-medium text-amber-800 dark:text-amber-200">
                  {report.warnings}
                </p>
              </div>
            </div>

            {/* Filter bar + Copy fix prompt */}
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div
                role="tablist"
                aria-label="Filter issues by severity"
                className="inline-flex rounded-lg border border-paper-strong bg-paper-card p-0.5"
              >
                {(
                  [
                    { id: "all", label: `All (${report.issues.length})` },
                    { id: "error", label: `Errors (${report.errors})` },
                    { id: "warning", label: `Warnings (${report.warnings})` },
                  ] as const
                ).map((tab) => (
                  <button
                    key={tab.id}
                    type="button"
                    role="tab"
                    aria-selected={filter === tab.id}
                    onClick={() => setFilter(tab.id)}
                    className={cn(
                      "rounded-md px-3 py-1.5 text-xs font-medium transition-colors",
                      filter === tab.id
                        ? "bg-saffron text-white shadow-sm dark:text-[#171411]"
                        : "text-ink-muted hover:text-ink"
                    )}
                  >
                    {tab.label}
                  </button>
                ))}
              </div>

              {report.errors > 0 && (
                <button
                  type="button"
                  onClick={handleCopyPrompt}
                  className={cn(
                    "inline-flex items-center gap-1.5 rounded-lg border px-4 py-2 text-xs font-medium transition-colors",
                    copiedPrompt
                      ? "border-forest-border bg-forest-soft text-forest"
                      : "border-paper-strong bg-paper-card text-ink hover:border-saffron/60 hover:text-saffron"
                  )}
                >
                  {copiedPrompt ? (
                    <>
                      <Check className="h-3.5 w-3.5" aria-hidden="true" />
                      Copied fix prompt!
                    </>
                  ) : (
                    <>
                      <Copy className="h-3.5 w-3.5" aria-hidden="true" />
                      Copy fix prompt
                    </>
                  )}
                </button>
              )}
            </div>

            {/* Issue list */}
            {filteredIssues.length === 0 ? (
              <div className="flex items-center gap-3 rounded-xl border border-forest-border bg-forest-soft p-5 text-sm text-forest">
                <CheckCircle2 className="h-5 w-5 shrink-0" aria-hidden="true" />
                <span>
                  {report.issues.length === 0
                    ? "All checks passed with zero errors and zero warnings."
                    : `No ${filter} issues found.`}
                </span>
              </div>
            ) : (
              <div className="space-y-3">
                {filteredIssues.map((issue, idx) => {
                  const isErr = issue.severity === "error";
                  return (
                    <div
                      key={`${issue.key}-${issue.code}-${idx}`}
                      className={cn(
                        "rounded-xl border border-l-4 bg-paper-card p-4 editorial-card",
                        isErr
                          ? "border-paper-border border-l-red-600"
                          : "border-paper-border border-l-amber-500"
                      )}
                    >
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <span className="break-all font-mono text-xs font-semibold text-ink">{issue.key}</span>
                        <span
                          className={cn(
                            "inline-flex items-center gap-1 rounded-full border px-2 py-0.5 font-mono text-[10.5px] font-medium uppercase tracking-wide",
                            isErr
                              ? "border-red-300 bg-red-50 text-red-700 dark:border-red-900 dark:bg-red-950/40 dark:text-red-300"
                              : "border-amber-300 bg-amber-50 text-amber-800 dark:border-amber-900 dark:bg-amber-950/40 dark:text-amber-300"
                          )}
                        >
                          {isErr ? (
                            <AlertCircle className="h-3 w-3" aria-hidden="true" />
                          ) : (
                            <AlertTriangle className="h-3 w-3" aria-hidden="true" />
                          )}
                          {issue.severity}
                        </span>
                      </div>

                      <p className="mt-2 text-sm font-medium text-ink">{issue.reason}</p>

                      <div className="mt-3 grid gap-2 sm:grid-cols-2">
                        <div className="min-w-0 rounded-lg border border-paper-border bg-paper p-2.5">
                          <p className="font-mono text-[10px] uppercase tracking-wider text-ink-subtle">English</p>
                          <p className="mt-0.5 break-words font-mono text-xs text-ink">
                            {issue.source || <span className="italic text-ink-subtle">(missing)</span>}
                          </p>
                        </div>
                        <div className="min-w-0 rounded-lg border border-paper-border bg-paper p-2.5">
                          <p className="font-mono text-[10px] uppercase tracking-wider text-ink-subtle">
                            Translation ({targetLang})
                          </p>
                          <p className="mt-0.5 break-words font-devanagari text-xs text-ink">
                            {issue.target || <span className="italic font-mono text-ink-subtle">(empty / missing)</span>}
                          </p>
                        </div>
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </section>
        )}
      </main>
    </div>
  );
}
