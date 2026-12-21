"""
sync_engine.py
--------------
Incremental localization sync (``synapse sync en.json --targets mr,hi``):
- Translates ONLY new or changed keys
- Marks removed keys as ``stale`` in both SQLite TM and ``synapse.lock``
- Never overwrites ``reviewed`` entries
- Writes deterministic ``synapse.lock`` tracking hashes, statuses, engine, and QA scores
"""

import json
import os
import time
from typing import Any, Dict, List, Optional, Tuple

from qa.linter import run_qa_checks
from tm.store import (
    DEFAULT_TM_PATH,
    TranslationMemory,
    compute_glossary_version,
    compute_source_hash,
)
from translator import OfflineTranslator

DEFAULT_LOCK_PATH = "synapse.lock"


def flatten_json(data: Any, prefix: str = "") -> Dict[str, str]:
    """Flattens nested JSON objects into dotted ``key.path -> string_value`` pairs."""
    flat: Dict[str, str] = {}
    if isinstance(data, dict):
        for k, v in data.items():
            full_key = f"{prefix}.{k}" if prefix else str(k)
            if isinstance(v, dict):
                flat.update(flatten_json(v, full_key))
            elif isinstance(v, str):
                flat[full_key] = v
    return flat


def set_nested_value(target: Dict[str, Any], dotted_key: str, value: Any) -> None:
    """Sets ``value`` inside ``target`` following dotted key segments."""
    parts = dotted_key.split(".")
    node: Dict[str, Any] = target
    for part in parts[:-1]:
        if part not in node or not isinstance(node[part], dict):
            node[part] = {}
        node = node[part]
    node[parts[-1]] = value


def rebuild_json_with_translations(template: Any, translated_flat: Dict[str, str], prefix: str = "") -> Any:
    """Rebuilds the nested JSON preserving non-string values verbatim."""
    if isinstance(template, dict):
        out: Dict[str, Any] = {}
        for k, v in template.items():
            full_key = f"{prefix}.{k}" if prefix else str(k)
            if isinstance(v, dict):
                out[k] = rebuild_json_with_translations(v, translated_flat, full_key)
            elif isinstance(v, str):
                out[k] = translated_flat.get(full_key, v)
            else:
                out[k] = v
        return out
    return template


def load_lockfile(lock_path: str = DEFAULT_LOCK_PATH) -> Dict[str, Any]:
    """Loads an existing ``synapse.lock`` JSON file or returns an empty structure."""
    if not os.path.exists(lock_path):
        return {"version": 1, "targets": {}}
    try:
        with open(lock_path, "r", encoding="utf-8") as f:
            data = json.load(f)
            if isinstance(data, dict) and "targets" in data:
                return data
    except Exception:
        pass
    return {"version": 1, "targets": {}}


def sync_localization(
    source_path: str,
    target_langs: List[str],
    *,
    source_lang: str = "en",
    out_dir: Optional[str] = None,
    tm_path: str = DEFAULT_TM_PATH,
    lock_path: str = DEFAULT_LOCK_PATH,
    glossary: Optional[Dict[str, str]] = None,
    engine: str = "argos",
    ollama_model: Optional[str] = None,
    tone: str = "Neutral",
    translator: Optional[OfflineTranslator] = None,
    max_retries: int = 2,
) -> Dict[str, Any]:
    """Synchronizes target locale JSON files incrementally against ``source_path``."""
    if not os.path.exists(source_path):
        raise FileNotFoundError(f"Source locale file not found: {source_path}")

    with open(source_path, "r", encoding="utf-8") as f:
        source_data = json.load(f)

    flat_src = flatten_json(source_data)
    active_keys = set(flat_src.keys())
    gloss_ver = compute_glossary_version(glossary)
    target_dir = out_dir or os.path.dirname(source_path) or "."
    os.makedirs(target_dir, exist_ok=True)

    tr = translator or OfflineTranslator()
    tm = TranslationMemory(tm_path)
    lock = load_lockfile(lock_path)
    lock["version"] = 1
    lock["source_file"] = os.path.basename(source_path)
    lock["source_lang"] = source_lang
    lock["glossary_version"] = gloss_ver
    lock["engine"] = engine
    lock["updated_at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())

    summary: Dict[str, Any] = {"source": source_path, "targets": {}, "lock_path": lock_path}

    try:
        for tgt in target_langs:
            tgt_path = os.path.join(target_dir, f"{tgt}.json")
            existing_flat: Dict[str, str] = {}
            if os.path.exists(tgt_path):
                with open(tgt_path, "r", encoding="utf-8") as f:
                    existing_flat = flatten_json(json.load(f))

            prev_lock_entries: Dict[str, Dict[str, Any]] = lock.get("targets", {}).get(tgt, {})
            new_lock_entries: Dict[str, Dict[str, Any]] = {}
            out_flat: Dict[str, str] = {}

            counts = {"translated": 0, "reused": 0, "reviewed_kept": 0, "stale": 0, "failed_qa": 0}
            qa_failures: List[Dict[str, Any]] = []

            for key, src_text in flat_src.items():
                src_hash = compute_source_hash(src_text)
                prev_meta = prev_lock_entries.get(key)

                # 1. Never overwrite a human-reviewed entry (lockfile or TM)
                if prev_meta and prev_meta.get("status") == "reviewed" and key in existing_flat:
                    out_flat[key] = existing_flat[key]
                    new_lock_entries[key] = {
                        **prev_meta,
                        "source_hash": src_hash,
                        "status": "reviewed",
                    }
                    counts["reviewed_kept"] += 1
                    continue

                reviewed_tm = tm.get_reviewed_for_key(key, tgt)
                if reviewed_tm is not None:
                    out_flat[key] = reviewed_tm.target_text
                    new_lock_entries[key] = {
                        "source_hash": src_hash,
                        "status": "reviewed",
                        "engine": reviewed_tm.engine,
                        "glossary_version": reviewed_tm.glossary_version,
                        "qa_score": reviewed_tm.qa_score,
                    }
                    counts["reviewed_kept"] += 1
                    continue

                # 2. Check exact SQLite TM hit (unchanged source + same lang + glossary + engine)
                tm_hit = tm.get(src_text, tgt, glossary_version=gloss_ver, engine=engine)
                if tm_hit and tm_hit.status in ("machine", "reviewed"):
                    out_flat[key] = tm_hit.target_text
                    new_lock_entries[key] = {
                        "source_hash": src_hash,
                        "status": tm_hit.status,
                        "engine": tm_hit.engine,
                        "glossary_version": gloss_ver,
                        "qa_score": tm_hit.qa_score,
                    }
                    counts["reused"] += 1
                    continue

                # 3. Also reuse if lockfile hash unchanged and target key still exists
                if (
                    prev_meta
                    and prev_meta.get("source_hash") == src_hash
                    and prev_meta.get("glossary_version") == gloss_ver
                    and prev_meta.get("engine") == engine
                    and key in existing_flat
                ):
                    out_flat[key] = existing_flat[key]
                    new_lock_entries[key] = prev_meta
                    counts["reused"] += 1
                    continue

                # 4. Translate new or changed key with QA check (+ post-edit retry loop)
                translated_text, qa_result, status = _translate_with_qa_retry(
                    tr,
                    src_text,
                    source_lang,
                    tgt,
                    glossary=glossary,
                    engine=engine,
                    ollama_model=ollama_model,
                    tone=tone,
                    max_retries=max_retries,
                )
                tm.put(
                    src_text,
                    tgt,
                    translated_text,
                    glossary_version=gloss_ver,
                    engine=engine,
                    status=status,
                    key_name=key,
                    qa_score=qa_result["score"],
                )
                out_flat[key] = translated_text
                new_lock_entries[key] = {
                    "source_hash": src_hash,
                    "status": status,
                    "engine": engine,
                    "glossary_version": gloss_ver,
                    "qa_score": qa_result["score"],
                }
                counts["translated"] += 1
                if status == "failed_qa":
                    counts["failed_qa"] += 1
                    qa_failures.append({"key": key, "issues": qa_result["issues"], "score": qa_result["score"]})

            # 5. Mark removed keys as stale (never silently dropped)
            stale_tm = tm.mark_stale_for_missing_keys(active_keys, tgt)
            for old_key, old_meta in prev_lock_entries.items():
                if old_key not in active_keys:
                    new_lock_entries[old_key] = {**old_meta, "status": "stale"}
                    counts["stale"] += 1
            if stale_tm > counts["stale"]:
                counts["stale"] = stale_tm

            # Write rebuilt target JSON file
            rebuilt = rebuild_json_with_translations(source_data, out_flat)
            with open(tgt_path, "w", encoding="utf-8") as f:
                json.dump(rebuilt, f, ensure_ascii=False, indent=2)

            lock.setdefault("targets", {})[tgt] = new_lock_entries
            summary["targets"][tgt] = {
                "path": tgt_path,
                "counts": counts,
                "qa_failures": qa_failures,
            }

        with open(lock_path, "w", encoding="utf-8") as f:
            json.dump(lock, f, ensure_ascii=False, indent=2)
    finally:
        tm.close()

    return summary


def _translate_with_qa_retry(
    tr: OfflineTranslator,
    source_text: str,
    from_code: str,
    to_code: str,
    *,
    glossary: Optional[Dict[str, str]] = None,
    engine: str = "argos",
    ollama_model: Optional[str] = None,
    tone: str = "Neutral",
    max_retries: int = 2,
) -> Tuple[str, Dict[str, Any], str]:
    """Translates text and retries post-editing via Ollama on QA failure up to ``max_retries``."""
    translated, _, _ = tr.translate_safe(
        source_text,
        from_code,
        to_code,
        preserve_code=True,
        glossary=glossary,
        engine=engine,
        ollama_model=ollama_model,
        tone=tone,
    )
    qa = run_qa_checks(source_text, translated, glossary=glossary)
    if qa["status"] == "PASS":
        return translated, qa, "machine"

    # Trigger post-edit retry loop on missing placeholder / glossary issues (or FAIL)
    needs_repair = qa["status"] == "FAIL" or any(
        ("token" in iss.lower() or "glossary" in iss.lower()) for iss in qa["issues"]
    )
    if not needs_repair:
        return translated, qa, "machine"

    # Phase 4 post-edit loop: re-prompt Ollama with the exact QA error(s)
    if engine == "ollama" and ollama_model:
        from ollama_engine import post_edit_with_ollama

        current_text = translated
        for _ in range(max_retries):
            try:
                edited = post_edit_with_ollama(
                    source_text=source_text,
                    bad_translation=current_text,
                    qa_issues=qa["issues"],
                    from_code=from_code,
                    to_code=to_code,
                    model=ollama_model,
                )
            except Exception:
                break
            current_text = edited
            qa = run_qa_checks(source_text, current_text, glossary=glossary)
            if qa["status"] == "PASS":
                return current_text, qa, "machine"
            still_broken = qa["status"] == "FAIL" or any(
                ("token" in iss.lower() or "glossary" in iss.lower()) for iss in qa["issues"]
            )
            if not still_broken:
                return current_text, qa, "machine"
        return current_text, qa, "failed_qa"

    return translated, qa, "failed_qa" if qa["status"] == "FAIL" else "machine"
