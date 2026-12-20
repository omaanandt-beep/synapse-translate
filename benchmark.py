"""
benchmark.py
------------
Lightweight performance & accuracy benchmark for SynapseTranslate.

Measures:
- Code & token-protection round-trip throughput
- Automated QA linter latency
- JSON i18n & SRT subtitle localization throughput (stubbed engine)
- Optional live Argos NMT latency across sample pairs (`--live`)

Usage:
    python benchmark.py
    python benchmark.py --live
"""

import argparse
import json
import sys
import time

from translator import OfflineTranslator, protect_tokens, restore_tokens, run_qa_checks


def run_core_benchmarks() -> None:
    sample_text = (
        "Welcome {user}! Run `git pull origin main` or visit https://github.com/docs "
        "and email support@example.com for help with {{app_name}}."
    )
    iterations = 500

    # 1. Token protection round-trip
    t0 = time.perf_counter()
    for _ in range(iterations):
        protected, token_map = protect_tokens(sample_text)
        restored = restore_tokens(protected, token_map)
        assert restored == sample_text
    tok_ms = ((time.perf_counter() - t0) * 1000) / iterations

    # 2. QA Linter latency
    glossary = {"SynapseTranslate": "SynapseTranslate"}
    t0 = time.perf_counter()
    for _ in range(iterations):
        qa = run_qa_checks(sample_text, sample_text, glossary=glossary)
        assert qa["status"] == "PASS"
    qa_ms = ((time.perf_counter() - t0) * 1000) / iterations

    # 3. JSON i18n structural pipeline (stubbed backend)
    tr = OfflineTranslator()
    tr.translate = lambda text, src, tgt: (f"[{tgt}] {text}", "direct")  # type: ignore[method-assign]
    payload = json.dumps({f"key_{i}": f"Hello {{user}} item {i}" for i in range(50)})
    t0 = time.perf_counter()
    out_json, count, _ = tr.translate_json_content(payload, "en", "es")
    json_ms = (time.perf_counter() - t0) * 1000
    assert count == 50
    assert len(json.loads(out_json)) == 50

    # 4. SRT subtitle pipeline (stubbed backend)
    srt = "\n\n".join(
        f"{i}\n00:00:{i:02d},000 --> 00:00:{i+1:02d},000\nSubtitle line {i} for demo."
        for i in range(1, 31)
    )
    t0 = time.perf_counter()
    _, cues, _ = tr.translate_srt_content(srt, "en", "fr")
    srt_ms = (time.perf_counter() - t0) * 1000
    assert cues == 30

    print("=== SynapseTranslate Core Benchmarks ===")
    print(f"Token protect/restore : {tok_ms:.3f} ms / string  ({iterations} runs, 100% intact)")
    print(f"QA linter check       : {qa_ms:.3f} ms / check   ({iterations} runs, 100% PASS)")
    print(f"JSON i18n (50 keys)   : {json_ms:.2f} ms total")
    print(f"SRT file (30 cues)    : {srt_ms:.2f} ms total")


def run_live_benchmarks() -> None:
    tr = OfflineTranslator()
    cases = [
        ("en", "es", "Good morning! Welcome to SynapseTranslate."),
        ("en", "fr", "This tool runs completely offline on your computer."),
        ("en", "hi", "Artificial intelligence is transforming modern technology."),
        ("es", "en", "Hola, este proyecto funciona sin conexión a internet."),
    ]
    print("\n=== Live Argos NMT Latency ===")
    for src, tgt, text in cases:
        out, route, ms = tr.translate_safe(text, src, tgt)
        print(f"[{src}->{tgt}] {ms:4d} ms ({route:6s}) => {out}")


def main() -> int:
    if sys.platform == "win32":
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    parser = argparse.ArgumentParser(description="Benchmark SynapseTranslate pipelines.")
    parser.add_argument("--live", action="store_true", help="Also run live Argos model latency tests")
    args = parser.parse_args()

    run_core_benchmarks()
    if args.live:
        run_live_benchmarks()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
