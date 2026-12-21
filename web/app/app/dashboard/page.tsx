"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { AppShell } from "@/components/AppShell";
import { Card, CardHeader, CardTitle } from "@/components/ui/card";
import { DataTable, StatusChip } from "@/components/ds";
import { api, type HealthResponse, type TMEntry, type TMStats } from "@/lib/api";

export default function DashboardPage() {
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [stats, setStats] = useState<TMStats | null>(null);
  const [recent, setRecent] = useState<TMEntry[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    Promise.all([api.health(), api.tmStats(), api.tmEntries({ limit: 8 })])
      .then(([h, s, e]) => {
        if (!active) return;
        setHealth(h);
        setStats(s);
        setRecent(e.entries);
      })
      .catch((err: Error) => {
        if (active) setError(err.message);
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  return (
    <AppShell title="Dashboard" subtitle="Local engine health and SQLite translation memory overview.">
      {loading && <p className="text-sm text-ink-subtle">Loading local workspace telemetry…</p>}
      {error && (
        <div className="mb-6 rounded-xl border border-red-300 bg-red-50 p-4 text-sm text-red-800">
          Could not reach local FastAPI server ({error}). Start it with <span className="font-mono">synapse serve</span>.
        </div>
      )}

      {!loading && !error && stats && (
        <>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <Card>
              <p className="font-mono text-[11px] uppercase text-ink-subtle">Total TM Entries</p>
              <p className="mt-2 font-serif text-3xl text-ink">{stats.total}</p>
            </Card>
            <Card>
              <p className="font-mono text-[11px] uppercase text-ink-subtle">Reviewed</p>
              <p className="mt-2 font-serif text-3xl text-emerald-800">{stats.by_status.reviewed ?? 0}</p>
            </Card>
            <Card>
              <p className="font-mono text-[11px] uppercase text-ink-subtle">Machine</p>
              <p className="mt-2 font-serif text-3xl text-sky-800">{stats.by_status.machine ?? 0}</p>
            </Card>
            <Card>
              <p className="font-mono text-[11px] uppercase text-ink-subtle">Stale / Failed QA</p>
              <p className="mt-2 font-serif text-3xl text-saffron-dark">
                {(stats.by_status.stale ?? 0) + (stats.by_status.failed_qa ?? 0)}
              </p>
            </Card>
          </div>

          <div className="mt-6 grid gap-4 md:grid-cols-2">
            <Card>
              <CardHeader>
                <CardTitle>Local Engines</CardTitle>
                <span className="font-mono text-[11px] text-emerald-700">● {health?.bind ?? "127.0.0.1"}</span>
              </CardHeader>
              <div className="flex flex-wrap gap-2">
                {(health?.engines ?? []).map((eng) => (
                  <span key={eng} className="rounded border border-paper-strong bg-paper-soft px-2.5 py-1 font-mono text-xs text-ink">
                    {eng}
                  </span>
                ))}
              </div>
              <p className="mt-3 text-xs text-ink-muted">
                Ollama models detected: {health?.ollama_models.length ? health.ollama_models.join(", ") : "none running"}
              </p>
            </Card>
            <Card>
              <CardHeader>
                <CardTitle>Quick Actions</CardTitle>
              </CardHeader>
              <div className="flex flex-wrap gap-2">
                <Link href="/app/translate/" className="rounded-lg bg-ink px-3 py-1.5 text-xs font-medium text-paper">Translate String</Link>
                <Link href="/app/sync/" className="rounded-lg border border-paper-strong bg-paper-soft px-3 py-1.5 text-xs font-medium text-ink">Sync Locale JSON</Link>
                <Link href="/app/review/" className="rounded-lg border border-paper-strong bg-paper-soft px-3 py-1.5 text-xs font-medium text-ink">Review Queue</Link>
                <Link href="/app/hunt/" className="rounded-lg border border-paper-strong bg-paper-soft px-3 py-1.5 text-xs font-medium text-ink">Hunt JSX/TSX</Link>
              </div>
            </Card>
          </div>

          <div className="mt-8">
            <h2 className="mb-3 font-serif text-xl text-ink">Recent Translation Memory</h2>
            <DataTable
              columns={[
                { key: "key", header: "Key", render: (r) => <span className="font-mono text-xs text-ink-subtle">{r.key_name ?? "—"}</span> },
                { key: "lang", header: "Target", render: (r) => <span className="font-mono text-xs">{r.target_lang}</span> },
                { key: "src", header: "Source", render: (r) => <span className="line-clamp-1">{r.source_text}</span> },
                { key: "tgt", header: "Target Text", render: (r) => <span className="font-devanagari line-clamp-1">{r.target_text}</span> },
                { key: "status", header: "Status", render: (r) => <StatusChip status={r.status} /> },
              ]}
              rows={recent}
              rowKey={(r) => `${r.source_hash}-${r.target_lang}-${r.engine}`}
              emptyMessage="Translation memory is empty. Translate a string or run Sync to populate it."
            />
          </div>
        </>
      )}
    </AppShell>
  );
}
