# SynapseTranslate — Local Localization Studio & CLI

![CI](https://github.com/omaanandt-beep/synapse-translate/actions/workflows/ci.yml/badge.svg)
![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/UI-Streamlit-FF4B4B?logo=streamlit&logoColor=white)
![Engines](https://img.shields.io/badge/Engines-Argos%20NMT%20%7C%20Ollama%20LLM%20%7C%20IndicTrans2-38BDF8)
![Privacy](https://img.shields.io/badge/Runtime-Local%20After%20Model%20Download-10B981)

**SynapseTranslate** (`synapse-i18n`) **runs locally after one-time model download** — a developer & document localization studio available both as a Streamlit web workspace (`app.py`) and a CI-ready CLI (`synapse` / `cli.py`).

Instead of competing with generic single-sentence translators, it handles the localization tasks that break naive tools:

- **Code & Token-Safe Protection:** keeps `` `inline code` ``, ```` ```fenced blocks``` ````, `{vars}`, `{{templates}}`, `%s/%d`, URLs, and emails untouched.
- **Structure-Preserving File Localization:** translates `.json` i18n values (keys/types preserved), `.srt` subtitles (timestamps preserved), and `.md` docs (code fences skipped).
- **Global Glossary Lock:** enforce `Source = Locked Target` rules across Studio, Files, Multi-Language Broadcast, and CLI.
- **Automated Localization QA Linter:** flags missing/altered variables, broken glossary locks, and UI text-length expansion (`+55%`), with CI exit codes (`--qa`).
- **Dual Local Engines:**
  - **Argos NMT (Default):** fast CPU inference across 16 languages (*Marathi uses a Hindi morphological bridge marked Beta*).
  - **Ollama Local LLM (Optional):** auto-detected at `localhost:11434` for modern, context-aware translation with tone control (`Neutral`, `Formal`, `Casual`, `Technical Docs`).
- **Persistent Local History:** saved on disk (`.synapse_history.json`, gitignored) with instant search and JSON export.

---

## Quick Start (Web Studio)

```bash
git clone https://github.com/omaanandt-beep/synapse-translate.git
cd synapse-translate

python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1

pip install -r requirements.txt
python setup_models.py          # One-time Argos model download
streamlit run app.py
```

*(Optional)* Unlock higher-quality local LLM translation & tone control:
```bash
ollama pull qwen2.5:3b
```
SynapseTranslate detects running Ollama models automatically — no API keys or config changes needed.

---

## Developer CLI & CI Usage

```bash
# Multi-language string translation with JSON output & QA check
python cli.py translate "Welcome {user}!" --from en --to es,fr,hi --json --qa

# Localize an i18n JSON file (keys & types preserved, exits 1 on QA FAIL)
python cli.py file locales/en.json --from en --to es --out locales/es.json --qa

# Translate SRT subtitles while preserving timestamps
python cli.py file demo.srt --from en --to hi --glossary glossary.txt --qa

# Use local Ollama LLM with tone control
python cli.py file README.md --from en --to fr --engine ollama --tone "Technical Docs"
```

---

## Architecture

| File | Purpose |
| :--- | :--- |
| `app.py` | Minimal obsidian Streamlit workspace (4 focused tabs: Translator, Files & Docs, Multi-Language, History) |
| `cli.py` | Scriptable CLI for local automation and CI/CD localization checks |
| `translator.py` | Core Argos pipeline, token protection, Glossary Lock, QA Linter, JSON/SRT/MD handlers |
| `ollama_engine.py` | Stdlib-only Ollama local LLM adapter with tone prompts |
| `language_routes.py` | 16-language registry and direct/pivot route discovery |
| `.github/workflows/ci.yml` | Automated pytest CI workflow |

---

## Running Tests & Evaluation

```bash
pytest tests/ -v
python -m eval.run_eval          # Run evaluation harness (chrF++, BLEU, placeholder & glossary checks)
```

<!-- EVAL_RESULTS_START -->
*Last run: `2026-12-21 16:32:40` · FLORES-200 devtest (50 samples/pair) · UI strings (200 strings/pair)*

### FLORES-200 devtest (`sacrebleu`)

| Engine | Pair | Samples | chrF++ | BLEU | p50 Latency |
| :--- | :--- | :---: | :---: | :---: | :---: |
| `argos` | `en->hi` | 50 | **57.79** | 36.19 | 250 ms |
| `argos` | `en->mr` | 50 | **22.79** | 1.52 | 238 ms |
| `ollama (qwen2.5:3b)` | `en->hi` | 10 | **25.07** | 5.57 | 14677 ms |

### Software-UI Strings (`eval/ui_strings.jsonl`)

| Engine | Pair | Samples | Placeholder Survival | Glossary Adherence | QA Pass Rate | p50 Latency |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| `argos` | `en->hi` | 200 | **99.6%** | **100.0%** | 98.0% | 90 ms |
| `argos` | `en->mr` | 200 | **99.6%** | **100.0%** | 97.0% | 92 ms |
| `ollama (qwen2.5:3b)` | `en->hi` | 15 | **78.6%** | **75.0%** | 80.0% | 5513 ms |

> Placeholder/glossary lock tokens use `Z{i}Z` (empirically best across 200 UI strings: 99.6% placeholders, 100.0% glossary).
> Ollama (`qwen2.5:3b`) `en->mr` hit >60s CPU timeouts and was stopped after partial `en->hi` measurement.
> IndicTrans2 (`ai4bharat/indictrans2-en-indic-dist-200M`) is HF `gated: auto` (no `HF_TOKEN` configured); `facebook/nllb-200-distilled-600M` (ungated, CC-BY-NC-4.0, ~2.4 GB) is wired in `engines/nllb.py` but download was stopped at 213 MB due to slow network (~45 min ETA).
<!-- EVAL_RESULTS_END -->

---

## License & Author

Released under the [MIT License](LICENSE). Built by **Om Tripathi**.
