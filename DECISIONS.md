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
