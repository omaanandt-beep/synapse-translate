"""
eval/run_eval.py
----------------
Real localization evaluation harness for SynapseTranslate.

Evaluates available engines on:
1. FLORES-200 devtest (``en -> hi``, ``en -> mr``) using ``sacrebleu`` chrF++ and BLEU.
2. 200 software-UI strings (``eval/ui_strings.jsonl``) measuring placeholder survival,
   glossary adherence, QA pass rate, and latency.

Results are written to ``eval/results.json`` and auto-injected into ``README.md``
between ``<!-- EVAL_RESULTS_START -->`` and ``<!-- EVAL_RESULTS_END -->``.
"""

import argparse
import json
import os
import re
import statistics
import sys
import tarfile
import time
import urllib.request
from typing import Any, Dict, List, Optional, Tuple

from engines.registry import EngineRegistry
from ollama_engine import get_preferred_model, list_ollama_models
from protect import PROTECTED_TOKEN_RE
from qa.linter import run_qa_checks
from translator import OfflineTranslator

EVAL_DIR = os.path.dirname(__file__)
ROOT_DIR = os.path.dirname(EVAL_DIR)
DATA_DIR = os.path.join(EVAL_DIR, "data")
UI_PATH = os.path.join(EVAL_DIR, "ui_strings.jsonl")
RESULTS_PATH = os.path.join(EVAL_DIR, "results.json")
README_PATH = os.path.join(ROOT_DIR, "README.md")

FLORES_URL = "https://dl.fbaipublicfiles.com/nllb/flores200_dataset.tar.gz"
FLORES_FILES = {
    "en": "flores200_dataset/devtest/eng_Latn.devtest",
    "hi": "flores200_dataset/devtest/hin_Deva.devtest",
    "mr": "flores200_dataset/devtest/mar_Deva.devtest",
}


def ensure_flores_devtest() -> Optional[Dict[str, List[str]]]:
    """Downloads FLORES-200 devtest (en/hi/mr only) into ``eval/data/`` if missing."""
    os.makedirs(DATA_DIR, exist_ok=True)
    local_paths = {lang: os.path.join(DATA_DIR, f"{lang}.devtest") for lang in FLORES_FILES}

    if not all(os.path.exists(p) for p in local_paths.values()):
        tar_path = os.path.join(DATA_DIR, "flores200_dataset.tar.gz")
        print(f"Downloading FLORES-200 devtest from {FLORES_URL} ...")
        try:
            urllib.request.urlretrieve(FLORES_URL, tar_path)
            with tarfile.open(tar_path, "r:gz") as tf:
                members = tf.getmembers()
                for lang, member_name in FLORES_FILES.items():
                    suffix = member_name.split("/", 1)[-1]
                    member = next((m for m in members if m.name.endswith(suffix)), None)
                    if member is None:
                        print(f"[WARN] Missing FLORES member ending with {suffix}", file=sys.stderr)
                        return None
                    extracted = tf.extractfile(member)
                    if extracted is None:
                        return None
                    with open(local_paths[lang], "wb") as out_f:
                        out_f.write(extracted.read())
        except Exception as ex:
            print(f"[WARN] Could not download FLORES-200 devtest: {ex}", file=sys.stderr)
            return None
        finally:
            if os.path.exists(tar_path):
                try:
                    os.remove(tar_path)
                except OSError:
                    pass

    data: Dict[str, List[str]] = {}
    for lang, p in local_paths.items():
        with open(p, "r", encoding="utf-8") as f:
            data[lang] = [line.strip() for line in f if line.strip()]
    return data


def load_ui_strings(path: str = UI_PATH) -> List[Dict[str, Any]]:
    """Loads the 200 software-UI test strings from JSONL."""
    if not os.path.exists(path):
        from eval.generate_ui_strings import generate_ui_strings
        generate_ui_strings(path)
    items: List[Dict[str, Any]] = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                items.append(json.loads(line))
    return items


def compute_sacrebleu(hypotheses: List[str], references: List[str]) -> Tuple[float, float]:
    """Returns ``(chrf_pp, bleu)`` computed with ``sacrebleu``."""
    import sacrebleu

    chrf = sacrebleu.corpus_chrf(hypotheses, [references], word_order=2)
    bleu = sacrebleu.corpus_bleu(hypotheses, [references])
    return round(float(chrf.score), 2), round(float(bleu.score), 2)


def eval_flores_pair(
    translator: OfflineTranslator,
    engine_name: str,
    src_lines: List[str],
    ref_lines: List[str],
    tgt_code: str,
    limit: int,
    ollama_model: Optional[str] = None,
) -> Dict[str, Any]:
    """Evaluates one engine on ``en -> tgt_code`` FLORES-200 devtest."""
    src_slice = src_lines[:limit]
    ref_slice = ref_lines[:limit]
    hyps: List[str] = []
    latencies: List[int] = []

    for sent in src_slice:
        try:
            out, _, ms = translator.translate_safe(
                sent,
                "en",
                tgt_code,
                preserve_code=False,
                engine=engine_name,
                ollama_model=ollama_model,
            )
            hyps.append(out)
            latencies.append(ms)
        except Exception as ex:
            print(f"    [WARN] sample failed ({engine_name} en->{tgt_code}): {ex}", file=sys.stderr)
            hyps.append("")

    chrf_pp, bleu = compute_sacrebleu(hyps, ref_slice)
    return {
        "pair": f"en->{tgt_code}",
        "engine": engine_name,
        "samples": len(src_slice),
        "chrf_pp": chrf_pp,
        "bleu": bleu,
        "p50_ms": int(statistics.median(latencies)) if latencies else 0,
        "mean_ms": round(statistics.mean(latencies), 1) if latencies else 0.0,
    }


def eval_ui_strings(
    translator: OfflineTranslator,
    engine_name: str,
    ui_items: List[Dict[str, Any]],
    tgt_code: str,
    limit: int,
    ollama_model: Optional[str] = None,
) -> Dict[str, Any]:
    """Evaluates placeholder survival, glossary adherence, QA pass rate, and latency."""
    subset = ui_items[:limit]
    total_tokens = 0
    survived_tokens = 0
    total_glossary = 0
    kept_glossary = 0
    qa_passes = 0
    latencies: List[int] = []

    for item in subset:
        src = item["source"]
        gloss = item.get("glossary") or {}
        try:
            out, _, ms = translator.translate_safe(
                src,
                "en",
                tgt_code,
                preserve_code=True,
                glossary=gloss,
                engine=engine_name,
                ollama_model=ollama_model,
            )
            latencies.append(ms)
        except Exception as ex:
            print(f"    [WARN] UI sample failed ({engine_name} en->{tgt_code}): {ex}", file=sys.stderr)
            out = ""

        src_tokens = PROTECTED_TOKEN_RE.findall(src)
        total_tokens += len(src_tokens)
        survived_tokens += sum(1 for tok in src_tokens if tok in out)

        for _, locked in gloss.items():
            total_glossary += 1
            if locked in out:
                kept_glossary += 1

        qa = run_qa_checks(src, out, glossary=gloss)
        if qa["status"] == "PASS":
            qa_passes += 1

    return {
        "pair": f"en->{tgt_code}",
        "engine": engine_name,
        "samples": len(subset),
        "placeholder_survival_pct": round((survived_tokens / total_tokens) * 100, 1) if total_tokens else 100.0,
        "glossary_adherence_pct": round((kept_glossary / total_glossary) * 100, 1) if total_glossary else 100.0,
        "qa_pass_pct": round((qa_passes / len(subset)) * 100, 1) if subset else 0.0,
        "p50_ms": int(statistics.median(latencies)) if latencies else 0,
    }


def format_readme_table(results: Dict[str, Any]) -> str:
    """Renders Markdown evaluation tables from real ``eval/results.json`` data."""
    lines = [
        f"*Last run: `{results['timestamp']}` · FLORES-200 devtest ({results['flores_limit']} samples/pair) · UI strings ({results['ui_limit']} strings/pair)*",
        "",
        "### FLORES-200 devtest (`sacrebleu`)",
        "",
        "| Engine | Pair | Samples | chrF++ | BLEU | p50 Latency |",
        "| :--- | :--- | :---: | :---: | :---: | :---: |",
    ]
    if results["flores"]:
        for row in results["flores"]:
            lines.append(
                f"| `{row['engine']}` | `{row['pair']}` | {row['samples']} | **{row['chrf_pp']:.2f}** | {row['bleu']:.2f} | {row['p50_ms']} ms |"
            )
    else:
        lines.append("| *(FLORES-200 unavailable)* | — | 0 | — | — | — |")

    lines.extend([
        "",
        "### Software-UI Strings (`eval/ui_strings.jsonl`)",
        "",
        "| Engine | Pair | Samples | Placeholder Survival | Glossary Adherence | QA Pass Rate | p50 Latency |",
        "| :--- | :--- | :---: | :---: | :---: | :---: | :---: |",
    ])
    for row in results["ui"]:
        lines.append(
            f"| `{row['engine']}` | `{row['pair']}` | {row['samples']} | "
            f"**{row['placeholder_survival_pct']:.1f}%** | **{row['glossary_adherence_pct']:.1f}%** | "
            f"{row['qa_pass_pct']:.1f}% | {row['p50_ms']} ms |"
        )
    if results.get("notes"):
        lines.append("")
        for note in results["notes"]:
            lines.append(f"> {note}")
    return "\n".join(lines)


def update_readme(results: Dict[str, Any], readme_path: str = README_PATH) -> None:
    """Replaces content between ``EVAL_RESULTS_START`` and ``EVAL_RESULTS_END`` in README."""
    if not os.path.exists(readme_path):
        return
    content = open(readme_path, "r", encoding="utf-8").read()
    start_marker = "<!-- EVAL_RESULTS_START -->"
    end_marker = "<!-- EVAL_RESULTS_END -->"
    if start_marker not in content or end_marker not in content:
        return
    table_md = format_readme_table(results)
    pattern = re.compile(rf"{re.escape(start_marker)}.*?{re.escape(end_marker)}", re.DOTALL)
    updated = pattern.sub(f"{start_marker}\n{table_md}\n{end_marker}", content)
    with open(readme_path, "w", encoding="utf-8") as f:
        f.write(updated)


def main() -> int:
    if sys.platform == "win32":
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass

    parser = argparse.ArgumentParser(description="Run SynapseTranslate evaluation harness.")
    parser.add_argument("--flores-limit", type=int, default=50, help="FLORES-200 samples per pair (max 1012)")
    parser.add_argument("--ui-limit", type=int, default=200, help="UI strings per pair (max 200)")
    parser.add_argument("--ollama-flores-limit", type=int, default=20, help="FLORES-200 samples per pair for Ollama CPU")
    parser.add_argument("--ollama-ui-limit", type=int, default=25, help="UI strings per pair for Ollama CPU")
    parser.add_argument("--engines", default="auto", help="Comma-separated engines or 'auto'")
    parser.add_argument("--pairs", default="hi,mr", help="Comma-separated target languages from en")
    parser.add_argument("--no-readme", action="store_true", help="Do not update README.md")
    args = parser.parse_args()

    translator = OfflineTranslator()
    reg = EngineRegistry()
    ollama_models = list_ollama_models()
    ollama_model = get_preferred_model(ollama_models)

    if args.engines == "auto":
        active_engines: List[str] = ["argos"]
        nllb = translator.engines.get("nllb")
        if nllb is not None and nllb.is_available("en", "mr"):
            active_engines.append("nllb")
        if ollama_model:
            active_engines.append("ollama")
        it2 = translator.engines.get("indictrans2")
        if it2 is not None and it2.is_available("en", "mr"):
            active_engines.append("indictrans2")
    else:
        active_engines = [e.strip() for e in args.engines.split(",") if e.strip()]

    target_langs = [t.strip() for t in args.pairs.split(",") if t.strip()]
    flores_data = ensure_flores_devtest()
    ui_items = load_ui_strings()

    notes: List[str] = []
    if not ollama_model and "ollama" not in active_engines:
        notes.append("Ollama daemon not running locally — skipped `ollama` engine.")
    if "indictrans2" not in active_engines:
        it2 = reg.get("indictrans2")
        if it2 is None or not it2.is_available("en", "mr"):
            notes.append("IndicTrans2 model weights not available locally — skipped `indictrans2` engine.")

    results: Dict[str, Any] = {
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        "flores_limit": args.flores_limit,
        "ui_limit": args.ui_limit,
        "engines_evaluated": active_engines,
        "flores": [],
        "ui": [],
        "notes": notes,
    }

    for eng in active_engines:
        f_limit = args.ollama_flores_limit if eng == "ollama" else args.flores_limit
        u_limit = args.ollama_ui_limit if eng == "ollama" else args.ui_limit
        for tgt in target_langs:
            print(f"[EVAL] Engine={eng} Pair=en->{tgt} (flores={f_limit}, ui={u_limit})")
            if flores_data and tgt in flores_data:
                f_row = eval_flores_pair(
                    translator,
                    eng,
                    flores_data["en"],
                    flores_data[tgt],
                    tgt,
                    limit=f_limit,
                    ollama_model=ollama_model if eng == "ollama" else None,
                )
                results["flores"].append(f_row)
                print(f"  FLORES: chrF++={f_row['chrf_pp']} BLEU={f_row['bleu']} p50={f_row['p50_ms']}ms")

            u_row = eval_ui_strings(
                translator,
                eng,
                ui_items,
                tgt,
                limit=u_limit,
                ollama_model=ollama_model if eng == "ollama" else None,
            )
            results["ui"].append(u_row)
            print(
                f"  UI: placeholders={u_row['placeholder_survival_pct']}% "
                f"glossary={u_row['glossary_adherence_pct']}% "
                f"qa_pass={u_row['qa_pass_pct']}% p50={u_row['p50_ms']}ms"
            )

    with open(RESULTS_PATH, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    print(f"Saved results -> {RESULTS_PATH}")

    if not args.no_readme:
        update_readme(results)
        print(f"Updated evaluation table in {README_PATH}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
