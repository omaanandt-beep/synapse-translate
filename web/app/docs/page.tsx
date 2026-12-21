import { SiteNav } from "@/components/SiteNav";
import { Card, CardTitle } from "@/components/ui/card";

export default function DocsPage() {
  return (
    <div className="min-h-screen bg-paper text-ink">
      <SiteNav />
      <main className="mx-auto max-w-4xl px-6 py-14">
        <p className="font-mono text-[11px] uppercase tracking-widest text-saffron-dark">Documentation</p>
        <h1 className="mt-2 font-serif text-4xl font-medium tracking-tight text-ink">
          Local localization, end to end.
        </h1>
        <p className="mt-3 text-base text-ink-muted">
          Everything runs on your laptop after a one-time model download. Use the web studio, the <span className="font-mono text-sm">synapse</span> CLI, or the FastAPI server bound to <span className="font-mono text-sm">127.0.0.1</span>.
        </p>

        <div className="mt-10 space-y-6">
          <Card>
            <CardTitle>1. Installation</CardTitle>
            <pre className="mt-3 overflow-x-auto rounded-lg bg-[#161412] p-4 font-mono text-xs text-[#FAF7F2]">
{`git clone https://github.com/omaanandt-beep/synapse-translate.git
cd synapse-translate
python -m venv .venv
pip install -e ".[eval,dev]"
python setup_models.py`}
            </pre>
          </Card>

          <Card>
            <CardTitle>2. CLI Commands</CardTitle>
            <pre className="mt-3 overflow-x-auto rounded-lg bg-[#161412] p-4 font-mono text-xs text-[#FAF7F2]">
{`# Multi-language string translation + QA check
synapse translate "Welcome {user}!" --from en --to hi,mr,es --qa

# Localize JSON, YAML, Gettext PO, SRT, or Markdown
synapse file locales/en.json --from en --to hi --qa
synapse file messages.po --from en --to ru
synapse file strings.yaml --from en --to mr

# Incremental sync backed by SQLite TM + synapse.lock
synapse sync locales/en.json --targets mr,hi --qa

# AST scan JSX/TSX hardcoded UI strings (tree-sitter)
synapse hunt ./src --apply --locale-out ./locales/en.json

# Start local FastAPI server + static web build
synapse serve --host 127.0.0.1 --port 8000`}
            </pre>
          </Card>

          <Card>
            <CardTitle>3. Supported Formats</CardTitle>
            <ul className="mt-3 list-disc space-y-1.5 pl-5 text-sm text-ink-muted">
              <li><span className="font-mono text-ink">.json</span> — recursive value translation preserving keys, nesting, booleans, and numbers.</li>
              <li><span className="font-mono text-ink">.yaml / .yml</span> — preserves keys, lists, and typed scalars via PyYAML.</li>
              <li><span className="font-mono text-ink">.po</span> — gettext catalogs via <span className="font-mono">polib</span> with CLDR plural slot sizing.</li>
              <li><span className="font-mono text-ink">.srt</span> — preserves cue indices and timestamps verbatim.</li>
              <li><span className="font-mono text-ink">.md / .txt</span> — skips fenced code blocks and preserves heading/list prefixes.</li>
              <li><span className="font-mono text-ink">ICU MessageFormat</span> — preserves <span className="font-mono">plural</span>/<span className="font-mono">select</span>/<span className="font-mono">selectordinal</span>, <span className="font-mono">#</span>, nested braces, and target CLDR categories.</li>
            </ul>
          </Card>

          <Card>
            <CardTitle>4. Per-Language Routing (`synapse.toml`)</CardTitle>
            <pre className="mt-3 overflow-x-auto rounded-lg bg-[#161412] p-4 font-mono text-xs text-[#FAF7F2]">
{`[routing]
default = "argos"

[routing.pairs]
"en->hi" = "argos"
"en->mr" = "indictrans2"

[routing.fallbacks]
"en->mr" = ["nllb", "argos"]`}
            </pre>
          </Card>
        </div>
      </main>
    </div>
  );
}
