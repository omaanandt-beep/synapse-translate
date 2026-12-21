"use client";

import { useState } from "react";
import { AppShell } from "@/components/AppShell";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { DataTable } from "@/components/ds";
import { api } from "@/lib/api";

interface Rule {
  source: string;
  target: string;
}

export default function GlossaryPage() {
  const [rules, setRules] = useState<Rule[]>([
    { source: "SynapseTranslate", target: "SynapseTranslate" },
    { source: "Workspace", target: "Workspace" },
    { source: "API Key", target: "API Key" },
  ]);
  const [srcTerm, setSrcTerm] = useState("");
  const [tgtTerm, setTgtTerm] = useState("");
  const [testInput, setTestInput] = useState("Open your Workspace inside SynapseTranslate and rotate your API Key.");
  const [testTarget, setTestTarget] = useState("hi");
  const [output, setOutput] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  function addRule() {
    if (!srcTerm.trim() || !tgtTerm.trim()) return;
    setRules((prev) => [...prev, { source: srcTerm.trim(), target: tgtTerm.trim() }]);
    setSrcTerm("");
    setTgtTerm("");
  }

  async function testGlossary() {
    setLoading(true);
    setError(null);
    try {
      const gloss = Object.fromEntries(rules.map((r) => [r.source, r.target]));
      const res = await api.translate({
        text: testInput,
        source: "en",
        target: testTarget,
        glossary: gloss,
        use_tm: false,
      });
      setOutput(res.translation);
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setLoading(false);
    }
  }

  return (
    <AppShell title="Glossary Lock" subtitle="Lock brand names and domain terms across every translation engine.">
      <Card>
        <div className="grid gap-3 sm:grid-cols-[1fr_1fr_auto]">
          <input
            value={srcTerm}
            onChange={(e) => setSrcTerm(e.target.value)}
            placeholder="Source term (e.g. Checkout)"
            className="rounded-lg border border-paper-strong bg-paper px-3 py-2 text-sm text-ink"
          />
          <input
            value={tgtTerm}
            onChange={(e) => setTgtTerm(e.target.value)}
            placeholder="Locked target (e.g. भुगतान)"
            className="rounded-lg border border-paper-strong bg-paper px-3 py-2 font-devanagari text-sm text-ink"
          />
          <Button onClick={addRule}>Add Rule</Button>
        </div>
      </Card>

      <div className="mt-5">
        <DataTable
          columns={[
            { key: "src", header: "Source Term", render: (r) => <span className="font-mono text-xs">{r.source}</span> },
            { key: "tgt", header: "Locked Target", render: (r) => <span className="font-devanagari font-medium">{r.target}</span> },
            {
              key: "del",
              header: "",
              align: "right",
              render: (r) => (
                <button
                  onClick={() => setRules((prev) => prev.filter((x) => x.source !== r.source))}
                  className="text-xs text-red-700 hover:underline"
                >
                  Remove
                </button>
              ),
            },
          ]}
          rows={rules}
          rowKey={(r) => r.source}
          emptyMessage="No glossary rules yet."
        />
      </div>

      <Card className="mt-6">
        <p className="font-mono text-[11px] uppercase text-ink-subtle">Live Glossary Test</p>
        <div className="mt-3 flex flex-col gap-3 sm:flex-row">
          <input
            value={testInput}
            onChange={(e) => setTestInput(e.target.value)}
            className="flex-1 rounded-lg border border-paper-strong bg-paper px-3 py-2 text-sm text-ink"
          />
          <select
            value={testTarget}
            onChange={(e) => setTestTarget(e.target.value)}
            className="rounded-lg border border-paper-strong bg-paper px-3 py-2 font-mono text-xs"
          >
            <option value="hi">hi</option>
            <option value="mr">mr</option>
            <option value="es">es</option>
          </select>
          <Button variant="saffron" onClick={testGlossary} disabled={loading}>
            {loading ? "Testing…" : "Test Lock"}
          </Button>
        </div>
        {error && <p className="mt-3 text-xs text-red-700">{error}</p>}
        {output && (
          <p className="mt-3 rounded-lg border border-paper-border bg-[#FFF9F3] p-3 font-devanagari text-sm text-ink">
            {output}
          </p>
        )}
      </Card>
    </AppShell>
  );
}
