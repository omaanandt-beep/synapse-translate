import { SiteNav } from "@/components/SiteNav";
import { DataTable, StatusChip } from "@/components/ds";
import resultsData from "@/data/results.json";

const HUNT_RESULTS = [
  { repo: "timolins/react-hot-toast (site/pages)", total: 20, real: 19, fp: 1, precision: "95.0%", note: "Brand name: GitHub" },
  { repo: "pmndrs/zustand (examples/demo/src)", total: 8, real: 4, fp: 4, precision: "50.0%", note: "Tech/brand names: Github, Zustand, JavaScript, TypeScript" },
  { repo: "pacocoursey/cmdk (website/components)", total: 43, real: 35, fp: 8, precision: "81.4%", note: "Brand/demo IDs: FUN-343, Linear, Figma, Slack, YouTube, Raycast" },
];

export default function BenchmarksPage() {
  return (
    <div className="min-h-screen bg-paper text-ink">
      <SiteNav />
      <main className="mx-auto max-w-5xl px-6 py-14">
        <p className="font-mono text-[11px] uppercase tracking-widest text-saffron-dark">Real Evaluation · Failures Included</p>
        <h1 className="mt-2 font-serif text-4xl font-medium tracking-tight text-ink">
          Benchmarks without cherry-picking.
        </h1>
        <p className="mt-3 max-w-2xl text-base text-ink-muted">
          Every number below comes directly from running <span className="font-mono text-sm">eval/run_eval.py</span>, real open-source React repositories, and <span className="font-mono text-sm">sacrebleu</span>. Where an engine performed poorly or could not be run, we publish it plainly.
        </p>

        {/* FLORES-200 */}
        <section className="mt-10">
          <h2 className="font-serif text-2xl text-ink">1. FLORES-200 devtest</h2>
          <p className="mt-1 text-sm text-ink-muted">
            Run timestamp: <span className="font-mono">{resultsData.timestamp}</span>
          </p>
          <div className="mt-4">
            <DataTable
              columns={[
                { key: "engine", header: "Engine", render: (r) => <span className="font-mono text-xs">{r.engine}</span> },
                { key: "pair", header: "Pair", render: (r) => <span className="font-mono text-xs">{r.pair}</span> },
                { key: "samples", header: "Samples", align: "right", render: (r) => r.samples },
                { key: "chrf", header: "chrF++", align: "right", render: (r) => <strong>{r.chrf_pp.toFixed(2)}</strong> },
                { key: "bleu", header: "BLEU", align: "right", render: (r) => r.bleu.toFixed(2) },
                { key: "p50", header: "p50 Latency", align: "right", render: (r) => <span className="font-mono text-xs">{r.p50_ms} ms</span> },
              ]}
              rows={resultsData.flores}
              rowKey={(r) => `${r.engine}-${r.pair}`}
            />
          </div>
        </section>

        {/* UI Strings */}
        <section className="mt-12">
          <h2 className="font-serif text-2xl text-ink">2. Software-UI Strings (`eval/ui_strings.jsonl`)</h2>
          <div className="mt-4">
            <DataTable
              columns={[
                { key: "engine", header: "Engine", render: (r) => <span className="font-mono text-xs">{r.engine}</span> },
                { key: "pair", header: "Pair", render: (r) => <span className="font-mono text-xs">{r.pair}</span> },
                { key: "samples", header: "Strings", align: "right", render: (r) => r.samples },
                { key: "ph", header: "Placeholder Survival", align: "right", render: (r) => <strong>{r.placeholder_survival_pct.toFixed(1)}%</strong> },
                { key: "gl", header: "Glossary Adherence", align: "right", render: (r) => <strong>{r.glossary_adherence_pct.toFixed(1)}%</strong> },
                { key: "qa", header: "QA Pass", align: "right", render: (r) => `${r.qa_pass_pct.toFixed(1)}%` },
                { key: "p50", header: "p50 Latency", align: "right", render: (r) => <span className="font-mono text-xs">{r.p50_ms} ms</span> },
              ]}
              rows={resultsData.ui}
              rowKey={(r) => `ui-${r.engine}-${r.pair}`}
            />
          </div>
        </section>

        {/* Post-edit loop */}
        <section className="mt-12">
          <h2 className="font-serif text-2xl text-ink">3. QA Post-Edit Retry Loop (Ollama `qwen2.5:3b`)</h2>
          <p className="mt-1 text-sm text-ink-muted">Measured on 15 UI strings (14 placeholders), max 2 retries on QA error.</p>
          <div className="mt-4 grid gap-4 sm:grid-cols-2">
            <div className="rounded-xl border border-red-200 bg-red-50/70 p-5">
              <div className="flex items-center justify-between">
                <span className="font-mono text-xs text-red-800">BEFORE RETRY LOOP</span>
                <StatusChip status="failed_qa" />
              </div>
              <p className="mt-2 font-serif text-3xl text-red-900">71.4%</p>
              <p className="mt-1 text-xs text-red-800">10 / 14 placeholders survived</p>
            </div>
            <div className="rounded-xl border border-emerald-200 bg-emerald-50/70 p-5">
              <div className="flex items-center justify-between">
                <span className="font-mono text-xs text-emerald-800">AFTER RETRY LOOP</span>
                <StatusChip status="reviewed" />
              </div>
              <p className="mt-2 font-serif text-3xl text-emerald-900">92.9%</p>
              <p className="mt-1 text-xs text-emerald-800">13 / 14 placeholders survived (+21.5 pts, 2 repaired)</p>
            </div>
          </div>
        </section>

        {/* Hunt precision */}
        <section className="mt-12">
          <h2 className="font-serif text-2xl text-ink">4. `synapse hunt` on 3 Real Open-Source React Repos</h2>
          <p className="mt-1 text-sm text-ink-muted">Combined precision: <strong>81.7% (58/71)</strong> with 0 syntax/CSS/attribute garbage findings.</p>
          <div className="mt-4">
            <DataTable
              columns={[
                { key: "repo", header: "Repository", render: (r) => <span className="font-mono text-xs">{r.repo}</span> },
                { key: "total", header: "Found", align: "right", render: (r) => r.total },
                { key: "real", header: "Real UI", align: "right", render: (r) => r.real },
                { key: "fp", header: "FP", align: "right", render: (r) => r.fp },
                { key: "precision", header: "Precision", align: "right", render: (r) => <strong>{r.precision}</strong> },
                { key: "note", header: "False Positive Types", render: (r) => <span className="text-xs text-ink-muted">{r.note}</span> },
              ]}
              rows={HUNT_RESULTS}
              rowKey={(r) => r.repo}
            />
          </div>
        </section>

        {/* Honest failures */}
        <section className="mt-12 rounded-xl border border-saffron-border bg-saffron-soft/60 p-6">
          <h2 className="font-serif text-2xl text-saffron-dark">Known Failures &amp; Limitations</h2>
          <ul className="mt-3 list-disc space-y-2 pl-5 text-sm text-ink">
            {resultsData.notes.map((n) => (
              <li key={n}>{n}</li>
            ))}
            <li><strong>Argos `en-&gt;mr` dictionary bridge scored `chrF++ 22.79 / BLEU 1.52`</strong> — clearly marked low-confidence fallback until neural Marathi weights are installed.</li>
            <li><strong>Ollama `qwen2.5:3b` on CPU</strong> scored `chrF++ 25.07 / BLEU 5.57` on `en-&gt;hi` (58× slower than Argos) and timed out on `en-&gt;mr`.</li>
          </ul>
        </section>
      </main>
    </div>
  );
}
