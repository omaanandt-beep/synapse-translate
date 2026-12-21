"""
server/app.py
-------------
Local FastAPI layer (``127.0.0.1``) exposing translation, batch broadcast,
file localization (.json/.yaml/.po/.srt/.md/.txt), incremental ``sync``,
AST ``hunt``, and SQLite Translation Memory management.
"""

import os
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from hunt.scanner import apply_hunt_findings, hunt_path
from ollama_engine import get_preferred_model, list_ollama_models
from qa.linter import run_qa_checks
from sync_engine import DEFAULT_LOCK_PATH, sync_localization
from tm.store import DEFAULT_TM_PATH, TranslationMemory, compute_glossary_version
from translator import OfflineTranslator


class TranslateRequest(BaseModel):
    text: str = Field(..., min_length=1)
    source: str = "en"
    target: str = "hi"
    engine: str = "argos"
    ollama_model: Optional[str] = None
    tone: str = "Neutral"
    preserve_code: bool = True
    glossary: Dict[str, str] = Field(default_factory=dict)
    use_tm: bool = True


class BatchRequest(BaseModel):
    text: str = Field(..., min_length=1)
    source: str = "en"
    targets: List[str] = Field(..., min_length=1)
    engine: str = "argos"
    ollama_model: Optional[str] = None
    tone: str = "Neutral"
    preserve_code: bool = True
    glossary: Dict[str, str] = Field(default_factory=dict)


class FileTranslateRequest(BaseModel):
    content: str
    filename: str = "messages.json"
    source: str = "en"
    target: str = "hi"
    engine: str = "argos"
    ollama_model: Optional[str] = None
    tone: str = "Neutral"
    preserve_code: bool = True
    glossary: Dict[str, str] = Field(default_factory=dict)


class SyncRequest(BaseModel):
    source_path: str
    targets: List[str] = Field(..., min_length=1)
    source_lang: str = "en"
    out_dir: Optional[str] = None
    lock_path: str = DEFAULT_LOCK_PATH
    engine: str = "argos"
    ollama_model: Optional[str] = None
    tone: str = "Neutral"
    glossary: Dict[str, str] = Field(default_factory=dict)


class HuntRequest(BaseModel):
    path: str
    apply: bool = False
    locale_out: Optional[str] = None
    include_js_ts: bool = False


class TMReviewRequest(BaseModel):
    source_text: str
    target_lang: str
    target_text: str
    glossary: Dict[str, str] = Field(default_factory=dict)
    engine: str = "argos"
    key_name: Optional[str] = None


def create_app(
    *,
    tm_path: str = DEFAULT_TM_PATH,
    translator: Optional[OfflineTranslator] = None,
    web_out_dir: Optional[str] = None,
) -> FastAPI:
    """Creates and configures the local SynapseTranslate FastAPI application."""
    app = FastAPI(
        title="SynapseTranslate Local API",
        version="0.4.0",
        description="Local-only localization studio API (binds to 127.0.0.1).",
        docs_url="/api/docs",
        redoc_url="/api/redoc",
    )
    tr = translator or OfflineTranslator()

    @app.get("/health")
    def health() -> Dict[str, Any]:
        models = list_ollama_models()
        return {
            "status": "ok",
            "bind": "127.0.0.1",
            "engines": tr.engines.names(),
            "ollama_models": models,
            "preferred_ollama": get_preferred_model(models),
        }

    @app.post("/translate")
    def translate_text(req: TranslateRequest) -> Dict[str, Any]:
        gloss_ver = compute_glossary_version(req.glossary)
        tm = TranslationMemory(tm_path)
        try:
            if req.use_tm:
                hit = tm.get(req.text, req.target, glossary_version=gloss_ver, engine=req.engine)
                if hit and hit.status in ("machine", "reviewed"):
                    qa = run_qa_checks(req.text, hit.target_text, glossary=req.glossary)
                    return {
                        "translation": hit.target_text,
                        "route": "tm_cache",
                        "status": hit.status,
                        "elapsed_ms": 0,
                        "qa": qa,
                    }

            out, route, elapsed_ms = tr.translate_safe(
                req.text,
                req.source,
                req.target,
                preserve_code=req.preserve_code,
                glossary=req.glossary,
                engine=req.engine,
                ollama_model=req.ollama_model,
                tone=req.tone,
            )
            qa = run_qa_checks(req.text, out, glossary=req.glossary)
            status = "failed_qa" if qa["status"] == "FAIL" else "machine"
            if req.use_tm:
                tm.put(
                    req.text,
                    req.target,
                    out,
                    glossary_version=gloss_ver,
                    engine=req.engine,
                    status=status,
                    qa_score=qa["score"],
                )
            return {
                "translation": out,
                "route": route,
                "status": status,
                "elapsed_ms": elapsed_ms,
                "qa": qa,
            }
        except Exception as ex:
            raise HTTPException(status_code=400, detail=str(ex)) from ex
        finally:
            tm.close()

    @app.post("/translate/batch")
    def translate_batch(req: BatchRequest) -> Dict[str, Any]:
        results = tr.translate_batch(
            req.text,
            req.source,
            req.targets,
            preserve_code=req.preserve_code,
            glossary=req.glossary,
            engine=req.engine,
            ollama_model=req.ollama_model,
            tone=req.tone,
        )
        return {"results": results}

    @app.post("/translate/file")
    def translate_file(req: FileTranslateRequest) -> Dict[str, Any]:
        ext = os.path.splitext(req.filename)[1].lower()
        try:
            kwargs = dict(
                preserve_code=req.preserve_code,
                glossary=req.glossary,
                engine=req.engine,
                ollama_model=req.ollama_model,
                tone=req.tone,
            )
            if ext == ".json":
                out, count, ms = tr.translate_json_content(req.content, req.source, req.target, **kwargs)
            elif ext in (".yaml", ".yml"):
                out, count, ms = tr.translate_yaml_content(req.content, req.source, req.target, **kwargs)
            elif ext == ".po":
                out, count, ms = tr.translate_po_content(req.content, req.source, req.target, **kwargs)
            elif ext == ".srt":
                out, count, ms = tr.translate_srt_content(req.content, req.source, req.target, **kwargs)
            else:
                out, count, ms = tr.translate_markdown_content(req.content, req.source, req.target, **kwargs)
            return {"filename": req.filename, "translated": out, "count": count, "elapsed_ms": ms}
        except Exception as ex:
            raise HTTPException(status_code=400, detail=str(ex)) from ex

    @app.post("/sync")
    def sync(req: SyncRequest) -> Dict[str, Any]:
        try:
            return sync_localization(
                req.source_path,
                req.targets,
                source_lang=req.source_lang,
                out_dir=req.out_dir,
                tm_path=tm_path,
                lock_path=req.lock_path,
                glossary=req.glossary,
                engine=req.engine,
                ollama_model=req.ollama_model,
                tone=req.tone,
                translator=tr,
            )
        except FileNotFoundError as ex:
            raise HTTPException(status_code=404, detail=str(ex)) from ex
        except Exception as ex:
            raise HTTPException(status_code=400, detail=str(ex)) from ex

    @app.post("/hunt")
    def hunt(req: HuntRequest) -> Dict[str, Any]:
        if not os.path.exists(req.path):
            raise HTTPException(status_code=404, detail=f"Path not found: {req.path}")
        findings = hunt_path(req.path, include_js_ts=req.include_js_ts)
        applied = None
        if req.apply:
            out_locale = req.locale_out or os.path.join(
                req.path if os.path.isdir(req.path) else os.path.dirname(req.path) or ".",
                "en.json",
            )
            files_mod, count = apply_hunt_findings(findings, out_locale)
            applied = {"files_modified": files_mod, "strings_extracted": count, "locale_out": out_locale}
        return {
            "count": len(findings),
            "findings": [f.to_dict() for f in findings],
            "applied": applied,
        }

    @app.get("/tm/stats")
    def tm_stats() -> Dict[str, Any]:
        tm = TranslationMemory(tm_path)
        try:
            return tm.stats()
        finally:
            tm.close()

    @app.get("/tm/entries")
    def tm_entries(target_lang: Optional[str] = None, status: Optional[str] = None, limit: int = 100) -> Dict[str, Any]:
        tm = TranslationMemory(tm_path)
        try:
            rows = tm.list_entries(target_lang=target_lang, status=status, limit=limit)
            return {
                "count": len(rows),
                "entries": [
                    {
                        "source_hash": r.source_hash,
                        "target_lang": r.target_lang,
                        "glossary_version": r.glossary_version,
                        "engine": r.engine,
                        "source_text": r.source_text,
                        "target_text": r.target_text,
                        "status": r.status,
                        "key_name": r.key_name,
                        "qa_score": r.qa_score,
                    }
                    for r in rows
                ],
            }
        finally:
            tm.close()

    @app.post("/tm/review")
    def tm_review(req: TMReviewRequest) -> Dict[str, Any]:
        tm = TranslationMemory(tm_path)
        try:
            gloss_ver = compute_glossary_version(req.glossary)
            entry = tm.mark_reviewed(
                req.source_text,
                req.target_lang,
                req.target_text,
                glossary_version=gloss_ver,
                engine=req.engine,
                key_name=req.key_name,
            )
            assert entry is not None
            return {
                "source_hash": entry.source_hash,
                "target_lang": entry.target_lang,
                "status": entry.status,
                "target_text": entry.target_text,
            }
        finally:
            tm.close()

    # Mount static Next.js export (`web/out`) if built — serves `/`, `/docs`, `/benchmarks`, `/app/*`
    resolved_web_dir = web_out_dir or os.path.join(
        os.path.dirname(os.path.dirname(__file__)), "web", "out"
    )
    if os.path.isdir(resolved_web_dir):
        app.mount("/", StaticFiles(directory=resolved_web_dir, html=True), name="web")

    return app
