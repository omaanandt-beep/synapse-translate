"use client";

import { useCallback, useEffect, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { PlaceholderChip, StatusChip } from "@/components/ds";
import { api, type TMEntry } from "@/lib/api";
import { extractPlaceholders } from "@/lib/utils";

export default function ReviewPage() {
  const [entries, setEntries] = useState<TMEntry[]>([]);
  const [activeIdx, setActiveIdx] = useState(0);
  const [draft, setDraft] = useState("");
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const loadEntries = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.tmEntries({ limit: 100 });
      setEntries(res.entries);
      setActiveIdx(0);
      setDraft(res.entries[0]?.target_text ?? "");
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadEntries();
  }, [loadEntries]);

  const active = entries[activeIdx];

  const selectIndex = useCallback(
    (idx: number) => {
      if (idx < 0 || idx >= entries.length) return;
      setActiveIdx(idx);
      setDraft(entries[idx].target_text);
      setNotice(null);
    },
    [entries]
  );

  const approveActive = useCallback(async () => {
    if (!active || saving) return;
    setSaving(true);
    setError(null);
    setNotice(null);
    try {
      await api.tmReview({
        source_text: active.source_text,
        target_lang: active.target_lang,
        target_text: draft,
        engine: active.engine,
        key_name: active.key_name,
      });
      setEntries((prev) =>
        prev.map((row, i) => (i === activeIdx ? { ...row, target_text: draft, status: "reviewed" } : row))
      );
      setNotice(`Approved & locked "${active.key_name ?? active.target_lang}" as reviewed.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setSaving(false);
    }
  }, [active, activeIdx, draft, saving]);

  useEffect(() => {
    function onKey(e: KeyboardEvent) {
      if ((e.target as HTMLElement)?.tagName === "TEXTAREA" || (e.target as HTMLElement)?.tagName === "INPUT") {
        if ((e.ctrlKey || e.metaKey) && e.key === "Enter") {
          e.preventDefault();
          approveActive();
        }
        return;
      }
      if (e.key === "j" || e.key === "J") selectIndex(activeIdx + 1);
      if (e.key === "k" || e.key === "K") selectIndex(activeIdx - 1);
      if (e.key === "a" || e.key === "A") approveActive();
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [activeIdx, approveActive, selectIndex]);

  const srcTokens = active ? extractPlaceholders(active.source_text) : [];

  return (
    <AppShell
      title="Review Queue"
      subtitle="Approve writes back to SQLite TM as reviewed. Shortcuts: J next · K prev · A approve · Ctrl+Enter save."
    >
      {loading && <p className="text-sm text-ink-subtle">Loading TM entries…</p>}
      {error && <div className="mb-4 rounded-xl border border-red-300 bg-red-50 p-4 text-sm text-red-800">{error}</div>}
      {notice && <div className="mb-4 rounded-xl border border-emerald-200 bg-emerald-50 p-3 text-sm text-emerald-900">{notice}</div>}

      {!loading && entries.length === 0 && (
        <Card>
          <p className="text-sm text-ink-muted">No entries in translation memory yet. Translate or sync a file first.</p>
        </Card>
      )}

      {!loading && active && (
        <div className="grid gap-5 md:grid-cols-[260px_1fr]">
          <div className="max-h-[32rem] space-y-2 overflow-y-auto pr-1">
            {entries.map((entry, idx) => (
              <button
                key={`${entry.source_hash}-${entry.target_lang}-${entry.engine}`}
                onClick={() => selectIndex(idx)}
                className={`w-full rounded-xl border p-3 text-left transition-colors ${
                  idx === activeIdx
                    ? "border-saffron bg-saffron-soft/60"
                    : "border-paper-border bg-paper-card hover:bg-paper-soft"
                }`}
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="truncate font-mono text-[11px] text-ink-subtle">
                    {entry.key_name ?? entry.target_lang}
                  </span>
                  <StatusChip status={entry.status} />
                </div>
                <p className="mt-1 line-clamp-1 text-xs text-ink">{entry.source_text}</p>
              </button>
            ))}
          </div>

          <Card>
            <div className="flex flex-wrap items-center justify-between gap-2 border-b border-paper-border pb-3">
              <div>
                <span className="font-mono text-xs text-ink-subtle">{active.key_name ?? "unnamed key"}</span>
                <span className="ml-2 font-mono text-[11px] text-saffron-dark">{active.target_lang} · {active.engine}</span>
              </div>
              <StatusChip status={active.status} />
            </div>

            <div className="mt-4">
              <p className="font-mono text-[11px] uppercase text-ink-subtle">Source</p>
              <p className="mt-1 rounded-lg border border-paper-border bg-paper-soft p-3 text-sm text-ink">
                {active.source_text}
              </p>
            </div>

            <div className="mt-4">
              <p className="font-mono text-[11px] uppercase text-ink-subtle">Target (editable)</p>
              <textarea
                value={draft}
                onChange={(e) => setDraft(e.target.value)}
                rows={4}
                className="mt-1 w-full rounded-lg border border-paper-strong bg-[#FFF9F3] p-3 font-devanagari text-base text-ink focus:border-saffron focus:outline-none"
              />
            </div>

            {srcTokens.length > 0 && (
              <div className="mt-3 flex flex-wrap gap-1.5">
                {srcTokens.map((tok) => (
                  <PlaceholderChip key={tok} token={tok} matched={draft.includes(tok)} />
                ))}
              </div>
            )}

            <div className="mt-5 flex flex-wrap items-center justify-between gap-3">
              <div className="flex gap-2">
                <Button variant="outline" size="sm" onClick={() => selectIndex(activeIdx - 1)} disabled={activeIdx === 0}>
                  Prev (K)
                </Button>
                <Button variant="outline" size="sm" onClick={() => selectIndex(activeIdx + 1)} disabled={activeIdx === entries.length - 1}>
                  Next (J)
                </Button>
              </div>
              <Button variant="saffron" onClick={approveActive} disabled={saving}>
                {saving ? "Saving…" : "Approve & Lock (A)"}
              </Button>
            </div>
          </Card>
        </div>
      )}
    </AppShell>
  );
}
