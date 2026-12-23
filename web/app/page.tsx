import Link from "next/link";
import { SiteNav } from "@/components/SiteNav";
import { BeforeAfterSlider } from "@/components/BeforeAfterSlider";
import { CopyableCodeBlock } from "@/components/CopyableCodeBlock";
import { DataTable, LanguageTierBadge, PlaceholderChip, StatusChip } from "@/components/ds";
import resultsData from "@/data/results.json";

const ACTION_YAML = `- name: Sync locales & enforce QA
  uses: omaanandt-beep/synapse-translate@main
  with:
    source: examples/demo-react-app/locales/en.json
    targets: hi,mr,es
    engine: argos
    fail-on-qa: "true"`;

const INSTALL_CMD = `pip install -e .
python setup_models.py          # one-time model download
synapse serve --port 8000       # serves API + /web UI`;

const LANGUAGE_TIERS = [
  { code: "hi", name: "Hindi (हिन्दी)", tier: "tier1" as const, note: "Benchmarked Argos NMT · chrF++ 57.79 / BLEU 36.19 on FLORES-200" },
  { code: "mr, hi, bn, ur", name: "NLLB-200 / IndicTrans2", tier: "neural-optional" as const, note: "Default en→mr via [marathi] extra: NLLB-200 chrF++ 46.04 / BLEU 13.25" },
  { code: "mr", name: "Marathi (मराठी) · Base", tier: "bridge-beta" as const, note: "Fallback only without [marathi] extra (chrF++ 22.79); default route prefers NLLB-200" },
  { code: "es, fr, de, it, pt", name: "European Pairs", tier: "neural-optional" as const, note: "Direct Argos NMT installed · not yet benchmarked on FLORES-200" },
  { code: "ru, ar, zh, ja, ko, tr, bn, ur", name: "Extended Global", tier: "neural-optional" as const, note: "Direct / English-pivot Argos NMT · not yet benchmarked on FLORES-200" },
];

const FAQS = [
  {
    q: "Does SynapseTranslate really run without a cloud API?",
    a: "Yes. After a one-time local model download (Argos NMT or optional NLLB-200 / IndicTrans2 weights), all translation, QA linting, glossary locking, SQLite translation memory, and file syncing execute locally on your machine.",
  },
  {
    q: "How does Marathi work — NLLB-200 vs Bridge Fallback · Beta?",
    a: "With the `[marathi]` extra installed, `synapse.toml` routes `en→mr` to neural `NLLB-200` by default (chrF++ 46.04 / BLEU 13.25 on FLORES-200, ungated). Because Argos Translate does not ship a standalone Marathi model, lightweight base-only installs fall back to the Hindi-to-Marathi bridge (chrF++ 22.79 / BLEU 1.52), which we transparently label Bridge Fallback · Beta.",
  },
  {
    q: "Will it break my React placeholders or JSON keys?",
    a: "No. Protected tokens (`{user}`, `{{count}}`, `%s`, inline code, URLs, emails, and ICU plural syntax) are isolated with `Z{i}Z` anchors before translation and verified afterward by the QA linter — achieving 99.6% placeholder survival and 100.0% glossary adherence on our 200-string UI suite.",
  },
  {
    q: "How does `synapse sync` handle human-edited translations?",
    a: "Entries promoted to `reviewed` in SQLite translation memory or `synapse.lock` are never overwritten by future automated syncs. Removed source keys are marked `stale` instead of silently disappearing.",
  },
  {
    q: "How much disk space and RAM do the local models need?",
    a: "Default Argos NMT language pairs use roughly 100–250 MB per pair on disk and run comfortably on a standard laptop CPU (<1 GB RAM). Optional neural Marathi extras are larger: IndicTrans2 (~1.1 GB, gated HF) or NLLB-200 (~2.4 GB, CC-BY-NC-4.0), recommending 4+ GB RAM (8 GB+ for smooth CPU inference). Optional Ollama (`qwen2.5:3b`) uses ~2 GB disk and ~4+ GB RAM for QA post-edit retries.",
  },
];

export default function LandingPage() {
  return (
    <div className="min-h-screen bg-paper text-ink">
      <SiteNav />

      {/* Hero */}
      <section className="mx-auto max-w-6xl px-6 pb-20 pt-14 md:pt-20">
        <div className="max-w-3xl">
          <p className="mb-4 inline-flex items-center gap-2 rounded-full border border-paper-strong bg-paper-card px-3 py-1 font-mono text-[11px] uppercase tracking-wider text-ink-muted">
            <span className="h-1.5 w-1.5 rounded-full bg-saffron" />
            Local-first localization studio &amp; CLI
          </p>
          <h1 className="font-serif text-5xl font-medium leading-[1.06] tracking-tight text-ink md:text-7xl">
            Ship your app in <span className="text-ink">Hindi</span> &amp; <span className="font-devanagari italic text-saffron">Marathi</span>. No cloud.
          </h1>
          <p className="mt-6 max-w-2xl text-lg leading-relaxed text-ink-muted">
            Generic translators corrupt <span className="font-mono text-sm text-ink">{`{placeholders}`}</span>, smash JSON keys, and send private docs to external APIs. SynapseTranslate keeps every key, glossary rule, ICU plural, and subtitle timestamp intact — locally, after a one-time model download.
          </p>
          <div className="mt-8 flex flex-wrap items-center gap-3">
            <Link
              href="/check/"
              className="rounded-lg bg-saffron px-5 py-2.5 text-sm font-medium text-white shadow-sm transition-colors hover:bg-saffron-dark dark:text-[#171411]"
            >
              Check your translation
            </Link>
            <Link
              href="/app/translate/"
              className="rounded-lg border border-saffron-border bg-saffron-soft px-5 py-2.5 text-sm font-medium text-saffron-dark transition-colors hover:bg-saffron hover:text-white dark:hover:text-[#171411]"
            >
              Launch Local Studio
            </Link>
            <Link
              href="/benchmarks/"
              className="rounded-lg border border-cobalt-border bg-cobalt-soft px-5 py-2.5 text-sm font-medium text-cobalt transition-colors hover:bg-cobalt hover:text-white"
            >
              Read Benchmarks (including failures)
            </Link>
          </div>
          <p className="mt-2.5 font-mono text-[11px] text-ink-subtle">
            Live Studio runs locally — run <span className="text-ink">synapse serve --port 8000</span> and open <span className="text-ink">http://127.0.0.1:8000</span> (GitHub Pages serves docs, demo &amp; benchmarks only).
          </p>
          <div className="mt-4 flex flex-wrap items-center gap-2 text-xs">
            <span className="inline-flex items-center gap-1.5 rounded-full border border-forest/25 bg-forest-soft px-2.5 py-1 font-medium text-forest">
              <span className="h-1.5 w-1.5 rounded-full bg-forest" />
              Hindi en→hi: Tier 1 · 57.79 chrF++
            </span>
            <span className="inline-block rounded-xl border border-saffron-border bg-saffron-soft px-2.5 py-1 leading-snug font-medium text-saffron-dark sm:rounded-full">
              Marathi en→mr: IndicTrans2 / NLLB neural via <span className="font-mono">[marathi]</span> extra · Argos bridge fallback
            </span>
            <a
              href="#language-tiers"
              className="inline-block rounded-xl border border-cobalt-border bg-cobalt-soft px-2.5 py-1 leading-snug font-medium text-cobalt transition-colors hover:bg-cobalt hover:text-white sm:rounded-full"
            >
              +14 more languages: EN · ES · FR · DE · AR · ZH · JA · KO · BN · UR…
            </a>
          </div>
          <div className="mt-5 flex flex-wrap items-center gap-x-3 gap-y-1 border-t border-paper-border/80 pt-4 font-mono text-[11px] uppercase tracking-wider text-ink-subtle">
            <span>MIT License</span>
            <span className="text-saffron">·</span>
            <span>Works Offline</span>
            <span className="text-saffron">·</span>
            <span className="font-semibold text-ink">Zero Telemetry</span>
            <span className="text-saffron">·</span>
            <span>React / Next.js / JSON / SRT</span>
          </div>
        </div>

        {/* 3-second illustrative hook: broken vs protected placeholder */}
        <div className="mt-10 grid gap-3 sm:grid-cols-2">
          <div className="rounded-xl border border-red-300/70 bg-red-50/70 p-4 dark:border-red-900/60 dark:bg-red-950/30">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-1.5">
                <span className="rounded border border-paper-strong bg-paper-card px-1.5 py-0.5 font-mono text-[9.5px] font-semibold uppercase tracking-wider text-ink-subtle">
                  Example
                </span>
                <span className="font-mono text-[10.5px] font-semibold uppercase tracking-wider text-red-700 dark:text-red-400">
                  Naive translator · broken
                </span>
              </div>
              <PlaceholderChip token="{उपयोगकर्ता}" matched={false} />
            </div>
            <p className="mt-2 font-devanagari text-sm text-ink">
              आपका स्वागत है <span className="rounded bg-red-100 px-1 font-mono text-xs text-red-800 dark:bg-red-900/50 dark:text-red-200">{`{उपयोगकर्ता}`}</span>!
            </p>
            <p className="mt-1.5 font-mono text-[11px] text-red-700 dark:text-red-400">
              KeyError: &apos;user&apos; — placeholder corrupted at runtime
            </p>
          </div>
          <div className="rounded-xl border border-forest-border bg-forest-soft/70 p-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-1.5">
                <span className="rounded border border-paper-strong bg-paper-card px-1.5 py-0.5 font-mono text-[9.5px] font-semibold uppercase tracking-wider text-ink-subtle">
                  Example
                </span>
                <span className="font-mono text-[10.5px] font-semibold uppercase tracking-wider text-forest">
                  SynapseTranslate · protected
                </span>
              </div>
              <PlaceholderChip token="{user}" matched />
            </div>
            <p className="mt-2 font-devanagari text-sm text-ink">
              आपका स्वागत है <span className="rounded bg-paper-card px-1 font-mono text-xs text-ink">{`{user}`}</span>!
            </p>
            <p className="mt-1.5 font-mono text-[11px] text-forest">
              Illustrative example — Z&#123;i&#125;Z anchor keeps &#123;user&#125; intact
            </p>
          </div>
        </div>

        <div className="mt-6">
          <BeforeAfterSlider />
        </div>
      </section>

      {/* Problem */}
      <section className="border-y border-paper-border bg-paper-soft/50 py-16">
        <div className="mx-auto max-w-6xl px-6">
          <p className="font-mono text-[11px] uppercase tracking-widest text-saffron-dark">The Problem</p>
          <h2 className="mt-2 font-serif text-3xl font-medium text-ink md:text-4xl">
            Why copy-pasting into cloud translators breaks real apps.
          </h2>
          <div className="mt-8 grid gap-5 md:grid-cols-3">
            <div className="editorial-card rounded-xl border border-paper-border border-t-4 border-t-red-600 bg-paper-card p-6">
              <div className="mb-3 flex gap-1.5">
                <PlaceholderChip token="{user}" matched={false} />
                <PlaceholderChip token="%d" matched={false} />
              </div>
              <h3 className="font-serif text-xl text-ink">Corrupted placeholders</h3>
              <p className="mt-2 text-sm leading-relaxed text-ink-muted">
                Naive MT translates variable names, drops printf specifiers, or rewrites markdown fences — silently crashing runtime formatting.
              </p>
            </div>
            <div className="editorial-card rounded-xl border border-paper-border border-t-4 border-t-forest bg-paper-card p-6">
              <div className="mb-3 flex gap-1.5">
                <StatusChip status="reviewed" />
                <StatusChip status="stale" />
              </div>
              <h3 className="font-serif text-xl text-ink">Overwritten human reviews</h3>
              <p className="mt-2 text-sm leading-relaxed text-ink-muted">
                Without a translation memory and lockfile, re-running scripts clobbers approved Marathi and Hindi copy every time a developer edits one string.
              </p>
            </div>
            <div className="editorial-card rounded-xl border border-paper-border border-t-4 border-t-cobalt bg-paper-card p-6">
              <div className="mb-3">
                <span className="rounded border border-cobalt-border bg-cobalt-soft px-2 py-0.5 font-mono text-[11px] font-medium text-cobalt">
                  src/App.tsx:14
                </span>
              </div>
              <h3 className="font-serif text-xl text-ink">Hardcoded JSX prose</h3>
              <p className="mt-2 text-sm leading-relaxed text-ink-muted">
                Strings hide inside React components until launch day. `synapse hunt` parses the real AST with tree-sitter and extracts them cleanly.
              </p>
            </div>
          </div>
        </div>
      </section>

      {/* How it works */}
      <section className="mx-auto max-w-6xl px-6 py-16">
        <p className="font-mono text-[11px] uppercase tracking-widest text-saffron-dark">How It Works</p>
        <h2 className="mt-2 font-serif text-3xl font-medium text-ink md:text-4xl">
          One local pipeline from JSX to reviewed locale files.
        </h2>
        <div className="mt-8 grid gap-6 md:grid-cols-4">
          {[
            { n: "01", title: "Hunt", desc: "Parse `.jsx`/`.tsx` with tree-sitter and extract hardcoded UI strings into `en.json`." },
            { n: "02", title: "Protect & Lock", desc: "Replace code, URLs, ICU plurals, and glossary terms with `Z{i}Z` anchors before inference." },
            { n: "03", title: "Sync & Memory", desc: "Translate only new or changed keys via SQLite TM, write `synapse.lock`, keep `reviewed` rows." },
            { n: "04", title: "QA & Review", desc: "Score every output, retry Ollama on QA failures, and approve edits via keyboard shortcuts." },
          ].map((step) => (
            <div key={step.n} className="editorial-card rounded-xl border border-paper-border bg-paper-card p-5">
              <span className="inline-flex h-7 w-7 items-center justify-center rounded-md bg-saffron-soft font-mono text-xs font-semibold text-saffron-dark">
                {step.n}
              </span>
              <h3 className="mt-3 font-serif text-xl text-ink">{step.title}</h3>
              <p className="mt-1.5 text-sm leading-relaxed text-ink-muted">{step.desc}</p>
            </div>
          ))}
        </div>
      </section>

      {/* GitHub Action (Editorial Dark Ink Contrast Band) */}
      <section className="bg-[#171411] py-16 text-[#F6F1E9] dark:border-y dark:border-paper-border dark:bg-[#0D0B0A]">
        <div className="mx-auto grid max-w-6xl gap-10 px-6 md:grid-cols-2 md:items-center">
          <div>
            <p className="font-mono text-[11px] uppercase tracking-widest text-[#F59A5D]">CI / GitHub Action</p>
            <h2 className="mt-2 font-serif text-3xl font-medium text-[#FFFDF9] md:text-4xl">
              Catch broken placeholders on every pull request.
            </h2>
            <p className="mt-3 text-sm leading-relaxed text-[#CFC6B8]">
              Drop <span className="font-mono text-[#F59A5D]">action.yml</span> into your workflow. On every PR touching <span className="font-mono text-[#F59A5D]">locales/en.json</span>, SynapseTranslate runs incremental sync, enforces glossary and placeholder QA, and posts a Markdown summary table straight on the pull request.
            </p>
          </div>
          <CopyableCodeBlock code={ACTION_YAML} label="github workflow · yaml" />
        </div>
      </section>

      {/* Proof table from eval/results.json */}
      <section className="mx-auto max-w-6xl px-6 py-16">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <p className="font-mono text-[11px] uppercase tracking-widest text-saffron-dark">Measured Proof</p>
            <h2 className="mt-2 font-serif text-3xl font-medium text-ink md:text-4xl">
              Real numbers from <span className="font-mono text-2xl">eval/results.json</span>.
            </h2>
          </div>
          <Link href="/benchmarks/" className="text-sm font-medium text-saffron-dark hover:underline">
            Full benchmark report →
          </Link>
        </div>

        <div className="mt-6 space-y-6">
          <DataTable
            columns={[
              { key: "engine", header: "Engine", render: (r) => <span className="font-mono text-xs font-medium">{r.engine}</span> },
              { key: "pair", header: "Pair", render: (r) => <span className="font-mono text-xs">{r.pair}</span> },
              { key: "samples", header: "Samples", align: "right", render: (r) => r.samples },
              { key: "chrf", header: "chrF++", align: "right", render: (r) => <strong>{r.chrf_pp.toFixed(2)}</strong> },
              { key: "bleu", header: "BLEU", align: "right", render: (r) => r.bleu.toFixed(2) },
              { key: "p50", header: "p50 Latency", align: "right", render: (r) => <span className="font-mono text-xs">{r.p50_ms} ms</span> },
            ]}
            rows={resultsData.flores}
            rowKey={(r) => `${r.engine}-${r.pair}`}
          />
          <DataTable
            columns={[
              { key: "engine", header: "Engine", render: (r) => <span className="font-mono text-xs font-medium">{r.engine}</span> },
              { key: "pair", header: "Pair", render: (r) => <span className="font-mono text-xs">{r.pair}</span> },
              { key: "samples", header: "UI Strings", align: "right", render: (r) => r.samples },
              { key: "ph", header: "Placeholders", align: "right", render: (r) => <strong>{r.placeholder_survival_pct.toFixed(1)}%</strong> },
              { key: "gl", header: "Glossary", align: "right", render: (r) => <strong>{r.glossary_adherence_pct.toFixed(1)}%</strong> },
              { key: "qa", header: "QA Pass", align: "right", render: (r) => `${r.qa_pass_pct.toFixed(1)}%` },
              { key: "p50", header: "p50 Latency", align: "right", render: (r) => <span className="font-mono text-xs">{r.p50_ms} ms</span> },
            ]}
            rows={resultsData.ui}
            rowKey={(r) => `ui-${r.engine}-${r.pair}`}
          />
          <p className="rounded-lg border border-paper-border bg-paper-soft/70 px-4 py-2.5 text-xs text-ink-muted">
            <strong className="text-ink">Note on Ollama row:</strong> <span className="font-mono">qwen2.5:3b</span> (chrF++ 25.07, p50 14,677 ms) is a small local 3B model baseline measured on laptop CPU — it stays opt-in for QA-assisted post-edit retries rather than bulk translation.
          </p>
        </div>
      </section>

      {/* Language tiers */}
      <section id="language-tiers" className="border-y border-paper-border bg-paper-soft/50 py-16">
        <div className="mx-auto max-w-6xl px-6">
          <p className="font-mono text-[11px] uppercase tracking-widest text-saffron-dark">Language Tiers</p>
          <h2 className="mt-2 font-serif text-3xl font-medium text-ink">Honest quality expectations per language.</h2>
          <div className="mt-6">
            <DataTable
              columns={[
                { key: "code", header: "Code", render: (r) => <span className="font-mono text-xs">{r.code}</span> },
                { key: "name", header: "Language", render: (r) => <span className="font-medium">{r.name}</span> },
                { key: "tier", header: "Tier", render: (r) => <LanguageTierBadge tier={r.tier} /> },
                { key: "note", header: "Notes", render: (r) => <span className="text-ink-muted">{r.note}</span> },
              ]}
              rows={LANGUAGE_TIERS}
              rowKey={(r) => `${r.code}-${r.tier}`}
            />
          </div>
        </div>
      </section>

      {/* Install & FAQ */}
      <section className="mx-auto max-w-6xl px-6 py-16">
        <div className="grid gap-12 md:grid-cols-2">
          <div className="min-w-0">
            <p className="font-mono text-[11px] uppercase tracking-widest text-saffron-dark">Install</p>
            <h2 className="mt-2 font-serif text-3xl font-medium text-ink">Up and running in 3 commands.</h2>
            <CopyableCodeBlock code={INSTALL_CMD} label="bash · quick start" className="mt-5" />
            <div className="mt-3 space-y-1 text-xs text-ink-subtle">
              <p>
                Optional neural Marathi extra: <span className="font-mono text-ink">pip install -e &quot;.[marathi]&quot;</span>
              </p>
              <p>
                Contributors (eval &amp; tests): <span className="font-mono text-ink">pip install -e &quot;.[eval,dev]&quot;</span>
              </p>
            </div>
          </div>
          <div className="min-w-0">
            <p className="font-mono text-[11px] uppercase tracking-widest text-saffron-dark">FAQ</p>
            <h2 className="mt-2 font-serif text-3xl font-medium text-ink">Straight answers.</h2>
            <div className="mt-5 divide-y divide-paper-border border-y border-paper-border">
              {FAQS.map((item) => (
                <details key={item.q} className="group py-4">
                  <summary className="cursor-pointer list-none font-medium text-ink flex justify-between items-center">
                    {item.q}
                    <span className="ml-4 font-mono text-saffron transition-transform group-open:rotate-45">+</span>
                  </summary>
                  <p className="mt-2 text-sm leading-relaxed text-ink-muted">{item.a}</p>
                </details>
              ))}
            </div>
          </div>
        </div>
      </section>

      <footer className="border-t border-paper-strong bg-[#171411] py-9 text-[#CFC6B8] dark:border-paper-border dark:bg-[#0D0B0A]">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-4 px-6 text-xs">
          <span className="font-serif text-sm text-[#FFFDF9]">Synapse<span className="text-[#F59A5D]">Translate</span> · MIT License</span>
          <span>Runs locally after one-time model download · Built by Om Tripathi</span>
        </div>
      </footer>
    </div>
  );
}
