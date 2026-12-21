"""
cli.py
------
SynapseTranslate Developer CLI for local-first & CI/CD localization workflows.

Commands:
    synapse translate "Hello {user}!" --from en --to es,fr,hi --qa
    synapse file locales/en.json --from en --to es --out locales/es.json --qa
    synapse sync locales/en.json --targets mr,hi --qa
    synapse hunt ./src --apply --locale-out ./locales/en.json
    synapse serve --host 127.0.0.1 --port 8000
"""

import argparse
import json
import os
import sys
from typing import Dict, Optional

from hunt.scanner import apply_hunt_findings, hunt_path
from ollama_engine import SUPPORTED_TONES, get_preferred_model, list_ollama_models
from sync_engine import DEFAULT_LOCK_PATH, sync_localization
from tm.store import DEFAULT_TM_PATH
from translator import OfflineTranslator, parse_glossary_text, run_qa_checks


def _load_glossary(path: Optional[str]) -> Dict[str, str]:
    if not path:
        return {}
    with open(path, "r", encoding="utf-8") as f:
        return parse_glossary_text(f.read())


def _resolve_ollama_model(requested_model: Optional[str]) -> str:
    if requested_model:
        return requested_model
    models = list_ollama_models()
    chosen = get_preferred_model(models)
    if not chosen:
        raise RuntimeError(
            "Ollama daemon is not running or has no models installed. "
            "Run `ollama pull qwen2.5:3b` or use `--engine argos`."
        )
    return chosen


def cmd_translate(args: argparse.Namespace) -> int:
    translator = OfflineTranslator()
    glossary = _load_glossary(args.glossary)
    targets = [t.strip() for t in args.to.split(",") if t.strip()]
    model = _resolve_ollama_model(args.model) if args.engine == "ollama" else None

    results = translator.translate_batch(
        args.text,
        args.source,
        targets,
        preserve_code=not args.no_protect,
        glossary=glossary,
        engine=args.engine,
        ollama_model=model,
        tone=args.tone,
    )

    failed = False
    if args.json:
        print(json.dumps(results, ensure_ascii=False, indent=2))
        failed = any(r["error"] or (args.qa and r["qa"] and r["qa"]["status"] == "FAIL") for r in results)
    else:
        for r in results:
            if r["error"]:
                print(f"[{r['code']}] ERROR: {r['error']}", file=sys.stderr)
                failed = True
                continue
            qa = r["qa"]
            qa_str = f" | QA {qa['score']} {qa['status']}" if qa else ""
            print(f"[{r['code']}] ({r['elapsed_ms']} ms{qa_str}) {r['translation']}")
            if args.qa and qa and qa["issues"]:
                for iss in qa["issues"]:
                    print(f"    ! {iss}", file=sys.stderr)
                if qa["status"] == "FAIL":
                    failed = True

    return 1 if failed else 0


def cmd_file(args: argparse.Namespace) -> int:
    if not os.path.exists(args.path):
        print(f"File not found: {args.path}", file=sys.stderr)
        return 2

    with open(args.path, "r", encoding="utf-8", errors="replace") as f:
        raw = f.read()

    ext = os.path.splitext(args.path)[1].lower()
    base = os.path.splitext(args.path)[0]
    out_path = args.out or f"{base}_{args.to}{ext}"

    translator = OfflineTranslator()
    glossary = _load_glossary(args.glossary)
    model = _resolve_ollama_model(args.model) if args.engine == "ollama" else None
    preserve = not args.no_protect

    kwargs = dict(
        preserve_code=preserve,
        glossary=glossary,
        engine=args.engine,
        ollama_model=model,
        tone=args.tone,
    )
    if ext == ".json":
        translated, count, elapsed_ms = translator.translate_json_content(raw, args.source, args.to, **kwargs)
        unit = "JSON values"
    elif ext in (".yaml", ".yml"):
        translated, count, elapsed_ms = translator.translate_yaml_content(raw, args.source, args.to, **kwargs)
        unit = "YAML values"
    elif ext == ".po":
        translated, count, elapsed_ms = translator.translate_po_content(raw, args.source, args.to, **kwargs)
        unit = "PO entries"
    elif ext == ".srt":
        translated, count, elapsed_ms = translator.translate_srt_content(raw, args.source, args.to, **kwargs)
        unit = "subtitle cues"
    else:
        translated, count, elapsed_ms = translator.translate_markdown_content(raw, args.source, args.to, **kwargs)
        unit = "blocks"

    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(translated)

    print(f"Translated {count} {unit} in {elapsed_ms} ms -> {out_path}")

    if args.qa and ext not in (".json", ".yaml", ".yml", ".po"):
        qa = run_qa_checks(raw, translated, glossary=glossary)
        print(f"QA Score: {qa['score']} ({qa['status']}) | length {qa['expansion_pct']:+d}%")
        for iss in qa["issues"]:
            print(f"  ! {iss}", file=sys.stderr)
        if qa["status"] == "FAIL":
            return 1

    return 0


def cmd_sync(args: argparse.Namespace) -> int:
    glossary = _load_glossary(args.glossary)
    targets = [t.strip() for t in args.targets.split(",") if t.strip()]
    model = _resolve_ollama_model(args.model) if args.engine == "ollama" else None

    summary = sync_localization(
        args.source_path,
        targets,
        source_lang=args.source,
        out_dir=args.out_dir,
        tm_path=args.tm,
        lock_path=args.lock,
        glossary=glossary,
        engine=args.engine,
        ollama_model=model,
        tone=args.tone,
    )

    if args.json:
        print(json.dumps(summary, ensure_ascii=False, indent=2))
    else:
        print(f"Synced {args.source_path} (lock: {summary['lock_path']})")
        for lang, info in summary["targets"].items():
            c = info["counts"]
            print(
                f"  [{lang}] translated={c['translated']} reused={c['reused']} "
                f"reviewed_kept={c['reviewed_kept']} stale={c['stale']} failed_qa={c['failed_qa']} -> {info['path']}"
            )
            for fail in info["qa_failures"]:
                print(f"    ! FAILED_QA {fail['key']}: {'; '.join(fail['issues'])}", file=sys.stderr)

    if args.qa:
        any_fail = any(info["counts"]["failed_qa"] > 0 for info in summary["targets"].values())
        return 1 if any_fail else 0
    return 0


def cmd_hunt(args: argparse.Namespace) -> int:
    if not os.path.exists(args.path):
        print(f"Path not found: {args.path}", file=sys.stderr)
        return 2

    findings = hunt_path(args.path, include_js_ts=args.include_js_ts)
    applied_info = None
    if args.apply and findings:
        out_locale = args.locale_out or os.path.join(
            args.path if os.path.isdir(args.path) else os.path.dirname(args.path) or ".",
            "en.json",
        )
        files_mod, count = apply_hunt_findings(findings, out_locale)
        applied_info = {"files_modified": files_mod, "strings_extracted": count, "locale_out": out_locale}

    if args.json:
        print(json.dumps({
            "count": len(findings),
            "findings": [f.to_dict() for f in findings],
            "applied": applied_info,
        }, ensure_ascii=False, indent=2))
    else:
        print(f"Found {len(findings)} hardcoded UI string(s) in {args.path}")
        for f in findings[:50]:
            tag = f"attr:{f.attr_name}" if f.attr_name else "text"
            print(f"  {f.file}:{f.line}:{f.col} [{tag}] \"{f.text}\" -> {f.suggested_key}")
        if len(findings) > 50:
            print(f"  ... ({len(findings) - 50} more; pass --json for full output)")
        if applied_info:
            print(
                f"Applied to {applied_info['files_modified']} file(s), "
                f"extracted {applied_info['strings_extracted']} key(s) -> {applied_info['locale_out']}"
            )
    return 0


def cmd_serve(args: argparse.Namespace) -> int:
    import uvicorn
    from server.app import create_app

    app = create_app(tm_path=args.tm)
    print(f"Starting SynapseTranslate API on http://{args.host}:{args.port} ...")
    uvicorn.run(app, host=args.host, port=args.port)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="synapse",
        description="SynapseTranslate — Local-First Localization CLI & API (Argos + Ollama + IndicTrans2/NLLB)",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--from", dest="source", default="en", help="Source language code (default: en)")
    common.add_argument("--glossary", help="Path to glossary file (`source = locked target` per line)")
    common.add_argument("--engine", choices=["argos", "ollama", "indictrans2", "nllb"], default="argos", help="Translation backend")
    common.add_argument("--model", help="Ollama model name (auto-picks best installed if omitted)")
    common.add_argument("--tone", choices=SUPPORTED_TONES, default="Neutral", help="Tone for Ollama LLM mode")
    common.add_argument("--no-protect", action="store_true", help="Disable code/variable/URL protection")
    common.add_argument("--qa", action="store_true", help="Run QA checks and exit 1 on failure")

    p_tr = sub.add_parser("translate", parents=[common], help="Translate text into one or more languages")
    p_tr.add_argument("text", help="Text to translate")
    p_tr.add_argument("--to", required=True, help="Comma-separated target codes, e.g. es,fr,hi")
    p_tr.add_argument("--json", action="store_true", help="Output structured JSON")
    p_tr.set_defaults(func=cmd_translate)

    p_file = sub.add_parser("file", parents=[common], help="Translate a .json, .yaml, .po, .srt, .md, or .txt file")
    p_file.add_argument("path", help="Path to input file")
    p_file.add_argument("--to", required=True, help="Target language code")
    p_file.add_argument("--out", help="Output file path")
    p_file.set_defaults(func=cmd_file)

    p_sync = sub.add_parser("sync", parents=[common], help="Incrementally sync a JSON locale file with TM + synapse.lock")
    p_sync.add_argument("source_path", help="Path to source locale JSON (e.g. locales/en.json)")
    p_sync.add_argument("--targets", required=True, help="Comma-separated target language codes (e.g. mr,hi)")
    p_sync.add_argument("--out-dir", help="Output directory for target JSON files")
    p_sync.add_argument("--tm", default=DEFAULT_TM_PATH, help="SQLite TM path")
    p_sync.add_argument("--lock", default=DEFAULT_LOCK_PATH, help="Lockfile path (default: synapse.lock)")
    p_sync.add_argument("--json", action="store_true", help="Output JSON summary")
    p_sync.set_defaults(func=cmd_sync)

    p_hunt = sub.add_parser("hunt", help="Scan .jsx/.tsx files for hardcoded UI strings via tree-sitter")
    p_hunt.add_argument("path", help="File or directory to scan")
    p_hunt.add_argument("--apply", action="store_true", help="Rewrite matches to {t('key')} and write en.json")
    p_hunt.add_argument("--locale-out", help="Output en.json path when using --apply")
    p_hunt.add_argument("--include-js-ts", action="store_true", help="Also scan .js and .ts files")
    p_hunt.add_argument("--json", action="store_true", help="Output JSON report")
    p_hunt.set_defaults(func=cmd_hunt)

    p_serve = sub.add_parser("serve", help="Start the local FastAPI server (127.0.0.1)")
    p_serve.add_argument("--host", default="127.0.0.1", help="Bind host (default: 127.0.0.1)")
    p_serve.add_argument("--port", type=int, default=8000, help="Bind port (default: 8000)")
    p_serve.add_argument("--tm", default=DEFAULT_TM_PATH, help="SQLite TM path")
    p_serve.set_defaults(func=cmd_serve)

    return parser


def main(argv: Optional[list] = None) -> int:
    if sys.platform == "win32":
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
            sys.stderr.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
