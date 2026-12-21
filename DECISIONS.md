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
