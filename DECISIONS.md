# DECISIONS.md

Log of autonomous engineering decisions made in this repository.
Each entry records: **date**, **decision**, and a **one-line reason**.

| Date | Decision | Reason |
| :--- | :--- | :--- |
| 2026-12-21 | Adopted AGENTS.md autonomous-mode rules. | Standardizes autonomous execution, self-verification, offline guarantees, and reporting for all future tasks in this repo. |
| 2026-12-21 | Used root `AGENTS.md` directly as the always-on workspace rule (no duplicate `.agents/rules/` copy). | Antigravity's customization system automatically loads root `AGENTS.md` as an always-active rule for the repository scope without duplicating content. |
| 2026-12-21 | Removed unused `gTTS`, `SpeechRecognition`, `pyttsx3`, and `click` from `requirements.txt` and moved `torch`/`transformers` to optional extra `[marathi]`. | Cuts default install size drastically and aligns dependencies with actual code paths. |
| 2026-12-21 | Deleted stub `benchmark.py` in favor of a real `eval/` harness using `sacrebleu` (chrF++, BLEU), placeholder survival, and glossary adherence. | Stub benchmarks with mocked callbacks do not measure real translation quality. |
| 2026-12-21 | Rephrased README privacy claims to "runs locally after one-time model download". | Accurate description since Argos/IndicTrans2 weights must be downloaded once before offline use. |
| 2026-12-21 | Split `translator.py` into `engines/`, `formats/`, `qa/`, `glossary/`, and `protect.py` while keeping `translator.py` as a backwards-compatible facade. | Improves modularity and testability with zero breaking changes to `app.py`, `cli.py`, or existing tests. |
| 2026-12-21 | Added `engines/indictrans2.py` targeting `ai4bharat/indictrans2-en-indic-dist-200M` (MIT, ~1.1 GB) inside optional extra `[marathi]`. | Best open-weights Marathi model; Hugging Face lists it as `gated: auto` so download requires accepting the license and setting `HF_TOKEN` once. Kept `HI_TO_MR_MAPPING` only as a `low-confidence-fallback`. |
| 2026-12-21 | Installed `sacrebleu` and excluded `eval/data/` from Git while committing `eval/ui_strings.jsonl` and `eval/results.json`. | Keeps repository lightweight while making FLORES-200 + UI evaluation 100% reproducible. |
| 2026-12-21 | Set `synapse.toml` routing: `en->hi` = `argos`, `en->mr` = `indictrans2` with `argos` (`low-confidence-fallback`) fallback; kept `ollama` opt-in. | Based on real eval: Argos scored chrF++ 57.79/BLEU 36.19 on `en->hi` (187 ms) vs chrF++ 22.79/BLEU 1.52 on `en->mr` bridge, and Ollama `qwen2.5:3b` timed out (>60s) on CPU. |
| 2026-12-21 | Switched placeholder/glossary lock tokens from `ZXQ{i}XZ` to `Z{i}Z` after measuring 6 formats on all 200 UI strings. | Raised placeholder survival from 98.7% to 99.6% (225/226) and glossary adherence from 97.0% to 100.0% (33/33). |
| 2026-12-21 | Added ungated `engines/nllb.py` (`facebook/nllb-200-distilled-600M`, CC-BY-NC-4.0, ~2.4 GB) into `en->mr` fallback chain (`indictrans2 -> nllb -> argos`). | Provides an ungated open-weights neural Marathi option alongside gated IndicTrans2; local download aborted at 213 MB due to slow connection. |
| 2026-12-21 | Kept `ollama (qwen2.5:3b)` strictly opt-in after real measured eval. | Scored chrF++ 25.07 / BLEU 5.57 / p50 14677 ms on `en->hi` (FLORES n=10) vs Argos's 57.79 / 36.19 / 250 ms; `en->mr` timed out on CPU. |
| 2026-12-21 | Added SQLite TM keyed on `(source_hash, target_lang, glossary_version, engine)` with `synapse sync` + `synapse.lock`. | Prevents redundant re-translation, protects `reviewed` entries, and marks removed keys `stale`. |
| 2026-12-21 | Chose `tree-sitter` (+ JS/TSX grammars) for `synapse hunt` over regex or Babel. | Fast, accurate AST parsing in pure Python wheels with zero Node.js runtime dependency; scored 81.7% precision across 3 real OSS React repos (58/71 findings, 0 syntax garbage). |
| 2026-12-21 | Triggered Ollama QA post-edit retry loop (max 2 retries) on any missing placeholder/glossary error, not only `FAIL`. | Measured real jump on Ollama `qwen2.5:3b` (`n=15` UI strings): placeholder survival rose from 71.4% (10/14) to 92.9% (13/14). |
| 2026-12-21 | Built `/web` with Next.js 15 static export, Tailwind, shadcn-style primitives, and Framer Motion using non-blocking Google Fonts CSS links. | Avoids `next/font/google` build stalls on slow networks while keeping static export offline-buildable (50s build, 15 routes). |
| 2026-12-21 | Moved FastAPI Swagger UI to `/api/docs` and `/api/redoc`. | Prevents FastAPI's built-in `/docs` from shadowing the static `/docs/` editorial documentation page served by `synapse serve`. |
| 2026-12-22 | Updated landing hero to "Hindi & Marathi", set slider default to 36%, fixed `onboarding.welcome` Marathi phrasing labeled as `edited Marathi reference`, separated `pip install -e .` from `[eval,dev]`, and added GitHub + `v0.3.0` nav link (no PyPI badge). | Aligns messaging with real eval tiers and avoids claiming an unpublished PyPI package or fabricating an Argos output. |
