# SynapseTranslate — Local Localization Studio & CLI

![CI](https://github.com/omaanandt-beep/synapse-translate/actions/workflows/ci.yml/badge.svg)
![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![Web](https://img.shields.io/badge/Web-Next.js%20%2B%20FastAPI-D95D14)
![Engines](https://img.shields.io/badge/Engines-Argos%20NMT%20%7C%20Ollama%20LLM%20%7C%20IndicTrans2%20%7C%20NLLB-38BDF8)
![Privacy](https://img.shields.io/badge/Runtime-Local%20After%20Model%20Download-10B981)
![License](https://img.shields.io/badge/License-MIT-171411)

**SynapseTranslate** (`synapse-i18n`) **runs locally after one-time model download** — a developer & document localization studio with an editorial Next.js web UI (`web/`), a FastAPI local backend (`synapse serve`), a scriptable CLI (`synapse`), SQLite translation memory, AST JSX/TSX hunting, and a GitHub Action (`action.yml`).

## Screenshots

| Light Mode (Warm Parchment) | Dark Mode (Warm Charcoal-Ink) |
| :---: | :---: |
| ![SynapseTranslate Light Mode](assets/preview-light.png?v=4) | ![SynapseTranslate Dark Mode](assets/preview-dark.png?v=4) |

### Side-by-Side English ↔ Marathi Diff Table (with Inline Token Pills)

![Side-by-side English and Marathi comparison table](assets/preview-diff-table.png?v=4)

## What It Does

- **Code & Token-Safe Protection (`protect.py`):** isolates `` `inline code` ``, ```` ```fenced blocks``` ````, `{vars}`, `{{templates}}`, `%s/%d`, URLs, emails, and ICU plural syntax with `Z{i}Z` lock anchors (99.6% placeholder survival, 100.0% glossary adherence on our 200-string UI suite).
- **Structure-Preserving Formats (`formats/`):** `.json`, `.srt`, `.md`, gettext `.po`, YAML, and ICU MessageFormat plurals (CLDR plural categories).
- **SQLite Translation Memory & Incremental Sync (`tm/`, `sync_engine.py`):** keyed on `(source_hash, target_lang, glossary_version, engine)`. Never overwrites `reviewed` entries, marks removed keys `stale`, and writes `synapse.lock`.
- **Global Glossary Lock & QA Linter (`glossary/`, `qa/`):** enforces `Source = Locked Target` rules, flags broken placeholders or UI text-length expansion, and supports an opt-in Ollama QA post-edit retry loop (max 2 retries, then marks `failed_qa`).
- **AST Hardcoded String Hunter (`hunt/`):** `synapse hunt <path> [--apply]` uses `tree-sitter` (JS/TS/TSX) to find hardcoded JSX prose without regex hacks.
- **Pluggable Local Engines (`engines/`, `synapse.toml`):**
  - **Argos NMT (Default):** fast CPU inference (`en->hi` Tier 1: `57.79 chrF++`; `en->mr` Hindi bridge fallback: `22.79 chrF++`, labeled `low-confidence-fallback`).
  - **IndicTrans2 / NLLB-200 (`[marathi]` extra):** wired into `synapse.toml` (`indictrans2 -> nllb -> argos`).
  - **Ollama Local LLM (Optional):** auto-detected at `localhost:11434` for tone control and QA-assisted retries (opt-in due to CPU latency).
- **Editorial Web Studio (`web/`):** Next.js App Router static export (15 routes) with Light/Dark mode toggle, side-by-side English ↔ Marathi demo diff table, one-click copyable snippets, `/docs`, `/benchmarks`, and `/app/{dashboard,translate,sync,review,glossary,hunt,lab,preview,settings}`.

---

## Quick Start

```bash
git clone https://github.com/omaanandt-beep/synapse-translate.git
cd synapse-translate

python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1

pip install -e .
python setup_models.py          # One-time Argos model download
synapse serve --port 8000       # Serves FastAPI + /web UI (Swagger at /api/docs)
```

Optional extras:
```bash
pip install -e ".[marathi]"     # IndicTrans2 / NLLB-200 neural Marathi weights
pip install -e ".[eval,dev]"    # Evaluation harness (sacrebleu) & pytest
```

*(Legacy Streamlit workspace is still available via `streamlit run app.py`.)*

---

## Developer CLI & GitHub Action

```bash
# Multi-language string translation with JSON output & QA check
synapse translate "Welcome {user}!" --from en --to hi,mr,es --json --qa

# Incremental sync using SQLite TM + synapse.lock (protects reviewed keys)
synapse sync locales/en.json --from en --targets hi,mr --qa

# Scan React/TypeScript files for hardcoded UI prose with tree-sitter
synapse hunt examples/demo-react-app/src --apply

# Localize JSON / SRT / MD / PO / YAML files
synapse file locales/en.json --from en --to hi --out locales/hi.json --qa
synapse file README.md --from en --to fr --engine ollama --tone "Technical Docs"
```

Use [action.yml](action.yml) in pull requests to run incremental sync + QA checks and post a Markdown summary comment (see `.github/workflows/i18n-sync.example.yml`).

---

## Architecture

| Path | Purpose |
| :--- | :--- |
| `web/` | Next.js App Router static export (editorial Light/Dark UI, 15 routes, `og-image.png`) |
| `server/app.py` | FastAPI backend (`127.0.0.1`) serving `/health`, `/translate*`, `/sync`, `/hunt`, `/tm/*`, and `web/out` (`/api/docs` for Swagger) |
| `cli.py` | Scriptable `synapse` CLI (`translate`, `file`, `sync`, `hunt`, `serve`) |
| `engines/` | Pluggable backends (`argos`, `ollama`, `indictrans2`, `nllb`, `marathi_bridge`, `registry`) |
| `formats/` | `.json`, `.srt`, `.md`, `.po`, `.yaml`, and ICU MessageFormat plural handlers |
| `tm/store.py` | SQLite translation memory (`machine`, `reviewed`, `stale`, `failed_qa`) |
| `sync_engine.py` | Incremental locale sync and `synapse.lock` writer |
| `hunt/scanner.py` | `tree-sitter` AST scanner for `.jsx`/`.tsx` |
| `protect.py`, `glossary/`, `qa/` | `Z{i}Z` lock tokens, glossary enforcement, and QA linter |
| `synapse.toml` | Per-language routing and fallback chain configuration |
| `eval/` | FLORES-200 devtest + 200 software-UI evaluation harness (`results.json`) |
| `action.yml` | Composite GitHub Action for PR localization sync & QA comments |
| `app.py` | Legacy Streamlit workspace |
| `.github/workflows/ci.yml` | Automated `pytest` and Next.js build CI workflow |

---

## Running Tests & Evaluation

```bash
pytest tests/ -v
python -m eval.run_eval          # Run evaluation harness (chrF++, BLEU, placeholder & glossary checks)
```

<!-- EVAL_RESULTS_START -->
*Last run: `2026-12-22` · FLORES-200 devtest (`n=50` Argos, `n=15` NLLB/IndicTrans2, `n=10` Ollama) · UI strings (`eval/ui_strings.jsonl`)*

### FLORES-200 devtest (`sacrebleu`)

| Engine | Pair | Samples | chrF++ | BLEU | p50 Latency |
| :--- | :--- | :---: | :---: | :---: | :---: |
| `argos` | `en->hi` | 50 | **57.79** | 36.19 | 250 ms |
| `nllb` | `en->mr` | 15 | **46.04** | **13.25** | 11981 ms |
| `indictrans2` | `en->mr` | 15 | **29.97** | 1.66 | 9459 ms |
| `argos` | `en->mr` | 50 | **22.79** | 1.52 | 238 ms |
| `ollama (qwen2.5:3b)` | `en->hi` | 10 | **25.07** | 5.57 | 14677 ms |

### Software-UI Strings (`eval/ui_strings.jsonl`)

| Engine | Pair | Samples | Placeholder Survival | Glossary Adherence | QA Pass Rate | p50 Latency |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| `argos` | `en->hi` | 200 | **99.6%** | **100.0%** | 98.0% | 90 ms |
| `argos` | `en->mr` | 200 | **99.6%** | **100.0%** | 97.0% | 92 ms |
| `nllb` | `en->mr` | 15 | **100.0%** | 25.0%* | 73.3% | 5123 ms |
| `indictrans2` | `en->mr` | 15 | **100.0%** | 0.0%* | 0.0%* | 2433 ms |
| `ollama (qwen2.5:3b)` | `en->hi` | 15 | **78.6%** | **75.0%** | 80.0% | 5513 ms |

> Placeholder/glossary lock tokens use `Z{i}Z` (empirically best across 200 UI strings: 99.6% placeholders, 100.0% glossary).
> `nllb` (`facebook/nllb-200-distilled-600M`, ungated, CC-BY-NC-4.0) is now the default `en->mr` engine in `synapse.toml` after more than doubling `chrF++` over the Argos Hindi bridge (`22.79 -> 46.04`) and outperforming un-preprocessed `indictrans2` (`29.97`).
> *Raw `nllb`/`indictrans2` UI eval ran `protect_tokens` without glossary lock injection; `indictrans2` also ran without AI4Bharat's `IndicProcessor` preprocessing under `transformers 5.x` compat shims.
> Ollama (`qwen2.5:3b`) `en->mr` hit >60s CPU timeouts and stays opt-in for QA post-edit retries.
<!-- EVAL_RESULTS_END -->

---

## License & Author

Released under the [MIT License](LICENSE). Built by **Om Tripathi**.
