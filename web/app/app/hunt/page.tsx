"use client";

import { useState } from "react";
import { AppShell } from "@/components/AppShell";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { DataTable } from "@/components/ds";
import { api, type HuntFinding } from "@/lib/api";

export default function HuntPage() {
  const [targetPath, setTargetPath] = useState("examples/demo-react-app/src");
  const [findings, setFindings] = useState<HuntFinding[]>([]);
  const [applied, setApplied] = useState<{ files_modified: number; strings_extracted: number; locale_out: string } | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function runHunt(apply: boolean) {
    setLoading(true);
    setError(null);
    setApplied(null);
    try {
      const res = await api.hunt({ path: targetPath, apply });
      setFindings(res.findings);
      setApplied(res.applied);
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setLoading(false);
    }
  }

  return (
    <AppShell title="Hunt (AST Scanner)" subtitle="Scan .jsx/.tsx files with tree-sitter for hardcoded UI strings.">
      <Card>
        <div className="flex flex-col gap-3 sm:flex-row">
          <input
            value={targetPath}
            onChange={(e) => setTargetPath(e.target.value)}
            className="flex-1 rounded-lg border border-paper-strong bg-paper px-3 py-2 font-mono text-xs text-ink"
            placeholder="examples/demo-react-app/src"
          />
          <Button variant="saffron" onClick={() => runHunt(false)} disabled={loading}>
            {loading ? "Scanning…" : "Scan AST"}
          </Button>
          <Button variant="outline" onClick={() => runHunt(true)} disabled={loading}>
            Apply &amp; Extract
          </Button>
        </div>
        {applied && (
          <p className="mt-3 rounded-lg border border-emerald-200 bg-emerald-50 p-3 text-xs text-emerald-900">
            Rewrote {applied.files_modified} file(s), extracted {applied.strings_extracted} key(s) →{" "}
            <span className="font-mono">{applied.locale_out}</span>.
          </p>
        )}
        {error && <p className="mt-3 text-xs text-red-700">{error}</p>}
      </Card>

      <div className="mt-6">
        <DataTable
          columns={[
            { key: "loc", header: "Location", render: (r) => <span className="font-mono text-[11px] text-ink-subtle">{r.file}:{r.line}</span> },
            { key: "kind", header: "Kind", render: (r) => <span className="font-mono text-xs">{r.attr_name ? `attr:${r.attr_name}` : r.kind}</span> },
            { key: "text", header: "Hardcoded Text", render: (r) => <span className="font-medium">{r.text}</span> },
            { key: "key", header: "Suggested Key", render: (r) => <span className="font-mono text-xs text-saffron-dark">{r.suggested_key}</span> },
          ]}
          rows={findings}
          rowKey={(r) => `${r.file}-${r.line}-${r.col}-${r.suggested_key}`}
          emptyMessage="Run Scan AST to discover hardcoded JSX/TSX UI strings."
        />
      </div>
    </AppShell>
  );
}
