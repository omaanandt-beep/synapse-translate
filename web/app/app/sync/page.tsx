"use client";

import { useState } from "react";
import { AppShell } from "@/components/AppShell";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { DataTable } from "@/components/ds";
import { api, type SyncResponse } from "@/lib/api";

export default function SyncPage() {
  const [sourcePath, setSourcePath] = useState("examples/demo-react-app/locales/en.json");
  const [targets, setTargets] = useState("hi,mr,es");
  const [engine, setEngine] = useState("argos");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<SyncResponse | null>(null);

  async function runSync() {
    setLoading(true);
    setError(null);
    try {
      const list = targets.split(",").map((s) => s.trim()).filter(Boolean);
      const res = await api.sync({ source_path: sourcePath, targets: list, engine });
      setResult(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setLoading(false);
    }
  }

  const rows = result
    ? Object.entries(result.targets).map(([lang, info]) => ({ lang, ...info.counts, path: info.path }))
    : [];

  return (
    <AppShell title="Sync" subtitle="Incrementally sync JSON locale files using SQLite TM and synapse.lock.">
      <Card>
        <div className="grid gap-4 md:grid-cols-3">
          <div>
            <label className="mb-1 block font-mono text-[11px] uppercase text-ink-subtle">Source JSON Path</label>
            <input
              value={sourcePath}
              onChange={(e) => setSourcePath(e.target.value)}
              className="w-full rounded-lg border border-paper-strong bg-paper px-3 py-2 font-mono text-xs text-ink"
            />
          </div>
          <div>
            <label className="mb-1 block font-mono text-[11px] uppercase text-ink-subtle">Targets (comma-separated)</label>
            <input
              value={targets}
              onChange={(e) => setTargets(e.target.value)}
              className="w-full rounded-lg border border-paper-strong bg-paper px-3 py-2 font-mono text-xs text-ink"
            />
          </div>
          <div>
            <label className="mb-1 block font-mono text-[11px] uppercase text-ink-subtle">Engine</label>
            <select
              value={engine}
              onChange={(e) => setEngine(e.target.value)}
              className="w-full rounded-lg border border-paper-strong bg-paper px-3 py-2 font-mono text-xs text-ink"
            >
              <option value="argos">argos</option>
              <option value="nllb">nllb</option>
              <option value="indictrans2">indictrans2</option>
            </select>
          </div>
        </div>
        <div className="mt-4 flex items-center gap-3">
          <Button variant="saffron" onClick={runSync} disabled={loading}>
            {loading ? "Syncing…" : "Run Incremental Sync"}
          </Button>
          {result && <span className="font-mono text-xs text-ink-subtle">Lock written: {result.lock_path}</span>}
        </div>
      </Card>

      {error && (
        <div className="mt-4 rounded-xl border border-red-300 bg-red-50 p-4 text-sm text-red-800">{error}</div>
      )}

      <div className="mt-6">
        <DataTable
          columns={[
            { key: "lang", header: "Target", render: (r) => <span className="font-mono text-xs font-semibold">{r.lang}</span> },
            { key: "tr", header: "Translated", align: "right", render: (r) => r.translated },
            { key: "re", header: "Reused (TM)", align: "right", render: (r) => r.reused },
            { key: "rv", header: "Reviewed Kept", align: "right", render: (r) => <strong className="text-emerald-800">{r.reviewed_kept}</strong> },
            { key: "st", header: "Stale", align: "right", render: (r) => r.stale },
            { key: "fq", header: "Failed QA", align: "right", render: (r) => <span className={r.failed_qa ? "font-semibold text-red-700" : ""}>{r.failed_qa}</span> },
            { key: "path", header: "Output File", render: (r) => <span className="font-mono text-[11px] text-ink-subtle">{r.path}</span> },
          ]}
          rows={rows}
          rowKey={(r) => r.lang}
          emptyMessage="Run a sync to translate new or changed keys and protect reviewed translations."
        />
      </div>
    </AppShell>
  );
}
