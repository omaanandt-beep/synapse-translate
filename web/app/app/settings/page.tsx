"use client";

import { useEffect, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { Card, CardTitle } from "@/components/ui/card";
import { LanguageTierBadge } from "@/components/ds";
import { api, type HealthResponse } from "@/lib/api";

export default function SettingsPage() {
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.health().then(setHealth).catch((err: Error) => setError(err.message));
  }, []);

  return (
    <AppShell title="Settings" subtitle="Local engine status, routing defaults, and privacy boundaries.">
      {error && (
        <div className="mb-5 rounded-xl border border-red-300 bg-red-50 p-4 text-sm text-red-800">
          API unreachable ({error}). Run <span className="font-mono">synapse serve</span>.
        </div>
      )}

      <div className="grid gap-5 md:grid-cols-2">
        <Card>
          <CardTitle>FastAPI Runtime</CardTitle>
          <dl className="mt-3 space-y-2 text-sm">
            <div className="flex justify-between">
              <dt className="text-ink-muted">Bind Host</dt>
              <dd className="font-mono">{health?.bind ?? "127.0.0.1"}</dd>
            </div>
            <div className="flex justify-between">
              <dt className="text-ink-muted">Status</dt>
              <dd className="font-mono text-emerald-700">{health?.status ?? "offline"}</dd>
            </div>
            <div className="flex justify-between">
              <dt className="text-ink-muted">Registered Engines</dt>
              <dd className="font-mono">{health?.engines.join(", ") ?? "—"}</dd>
            </div>
            <div className="flex justify-between">
              <dt className="text-ink-muted">Ollama Models</dt>
              <dd className="font-mono">{health?.ollama_models.join(", ") || "none"}</dd>
            </div>
          </dl>
        </Card>

        <Card>
          <CardTitle>Routing Policy (`synapse.toml`)</CardTitle>
          <div className="mt-3 space-y-2.5 text-sm">
            <div className="flex items-center justify-between">
              <span className="font-mono text-xs">en -&gt; hi</span>
              <LanguageTierBadge tier="tier1" />
            </div>
            <div className="flex items-center justify-between">
              <span className="font-mono text-xs">en -&gt; mr</span>
              <LanguageTierBadge tier="neural-optional" />
            </div>
            <div className="flex items-center justify-between">
              <span className="font-mono text-xs">en -&gt; mr (fallback)</span>
              <LanguageTierBadge tier="bridge-beta" />
            </div>
          </div>
          <p className="mt-3 text-xs text-ink-subtle">
            Edit <span className="font-mono">synapse.toml</span> in the repo root to customize per-language routing chains.
          </p>
        </Card>
      </div>
    </AppShell>
  );
}
