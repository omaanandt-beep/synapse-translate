"use client";

import { useState } from "react";
import { AppShell } from "@/components/AppShell";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { PlaceholderChip } from "@/components/ds";
import { api, type TranslateResponse } from "@/lib/api";
import { extractPlaceholders } from "@/lib/utils";

const SAMPLES = [
  { label: "ICU Plural", text: "{count, plural, =0 {No pending reviews} one {# pending review} other {# pending reviews}}" },
  { label: "Nested ICU + Var", text: "Hello {user}, {count, plural, one {you have # message} other {you have # messages}}." },
  { label: "Code + URL", text: "Run `synapse sync en.json --targets hi,mr --qa` or read https://github.com/docs." },
];

export default function LabPage() {
  const [text, setText] = useState(SAMPLES[0].text);
  const [target, setTarget] = useState("ru");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<TranslateResponse | null>(null);

  async function runLab() {
    setLoading(true);
    setError(null);
    try {
      const res = await api.translate({ text, source: "en", target, preserve_code: true, use_tm: false });
      setResult(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setLoading(false);
    }
  }

  const tokens = extractPlaceholders(text);

  return (
    <AppShell title="ICU & QA Lab" subtitle="Stress-test ICU plural categories (CLDR), nested braces, and placeholder survival.">
      <div className="mb-4 flex flex-wrap gap-2">
        {SAMPLES.map((s) => (
          <Button key={s.label} variant="outline" size="sm" onClick={() => setText(s.text)}>
            {s.label}
          </Button>
        ))}
      </div>

      <Card>
        <textarea
          value={text}
          onChange={(e) => setText(e.target.value)}
          rows={4}
          className="w-full rounded-lg border border-paper-strong bg-paper p-3 font-mono text-xs text-ink"
        />
        <div className="mt-3 flex flex-wrap items-center justify-between gap-3">
          <div className="flex flex-wrap gap-1.5">
            {tokens.map((tok) => (
              <PlaceholderChip key={tok} token={tok} matched={result ? result.translation.includes(tok) : true} />
            ))}
          </div>
          <div className="flex items-center gap-2">
            <select
              value={target}
              onChange={(e) => setTarget(e.target.value)}
              className="rounded-md border border-paper-strong bg-paper px-2.5 py-1.5 font-mono text-xs"
            >
              <option value="hi">hi (one/other)</option>
              <option value="mr">mr (one/other)</option>
              <option value="ru">ru (one/few/many/other)</option>
              <option value="ar">ar (zero/one/two/few/many/other)</option>
              <option value="ja">ja (other)</option>
              <option value="es">es (one/other)</option>
            </select>
            <Button variant="saffron" onClick={runLab} disabled={loading}>
              {loading ? "Running…" : "Test ICU & QA"}
            </Button>
          </div>
        </div>
      </Card>

      {error && <div className="mt-4 rounded-xl border border-red-300 bg-red-50 p-4 text-sm text-red-800">{error}</div>}
      {result && (
        <Card className="mt-5">
          <div className="flex items-center justify-between">
            <span className="font-mono text-[11px] uppercase text-ink-subtle">Output ({target})</span>
            <span className="font-mono text-xs text-ink-muted">
              QA {result.qa.score} ({result.qa.status}) · {result.elapsed_ms} ms
            </span>
          </div>
          <pre className="mt-3 whitespace-pre-wrap rounded-lg border border-paper-border bg-[#FFF9F3] p-3 font-mono text-xs text-ink">
            {result.translation}
          </pre>
        </Card>
      )}
    </AppShell>
  );
}
