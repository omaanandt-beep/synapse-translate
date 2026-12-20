# SynapseTranslate — 100% Local Localization Studio & CLI

![CI](https://github.com/omaanandt-beep/synapse-translate/actions/workflows/ci.yml/badge.svg)
![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/UI-Streamlit-FF4B4B?logo=streamlit&logoColor=white)
![Engines](https://img.shields.io/badge/Engines-Argos%20NMT%20%7C%20Ollama%20LLM-38BDF8)
![Privacy](https://img.shields.io/badge/Runtime-100%25%20Offline-10B981)

**SynapseTranslate** is a **100% local, zero-cloud developer & document localization studio** — available both as a sleek web workspace (`app.py`) and a CI-ready command-line tool (`cli.py`).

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

## Running Tests & Benchmarks

```bash
pytest tests/ -v
python benchmark.py          # Core pipeline overhead
python benchmark.py --live   # Include live Argos model latency
```

Latest core pipeline benchmark (stubbed backend, CPU):
- **Token protect/restore:** `0.008 ms / string` (100% intact)
- **QA linter check:** `0.009 ms / check` (100% PASS)
- **JSON i18n (50 keys):** `0.24 ms` total
- **SRT file (30 cues):** `0.35 ms` total

---

## License & Author

Released under the [MIT License](LICENSE). Built by **Om Tripathi**.
