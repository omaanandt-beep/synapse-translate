"""
translator.py
-------------
Backwards-compatible facade composing modular packages:
- ``engines/``   (TranslationEngine, ArgosEngine, OllamaEngine, EngineRegistry + synapse.toml)
- ``formats/``   (.json, .srt, .md/.txt translators)
- ``qa/``        (automated QA linter & corruption detector)
- ``glossary/``  (glossary lock parser & applier)
- ``protect.py`` (code/URL/email/placeholder protection)
"""

import time
from typing import Any, Dict, List, Optional, Tuple

from engines.argos import ArgosEngine
from engines.base import TranslationError
from engines.marathi_bridge import (
    HI_TO_MR_MAPPING,
    MR_TO_HI_MAPPING,
    convert_hindi_to_marathi,
    convert_marathi_to_hindi,
)
from engines.registry import EngineRegistry
from formats.icu import has_icu_syntax, translate_icu_message
from formats.json_fmt import translate_json_content as _translate_json
from formats.markdown_fmt import translate_markdown_content as _translate_md
from formats.po_fmt import translate_po_content as _translate_po
from formats.srt_fmt import translate_srt_content as _translate_srt
from formats.yaml_fmt import translate_yaml_content as _translate_yaml
from glossary.lock import apply_glossary_locks, parse_glossary_text
from language_routes import REQUESTED_LANGUAGES, RouteRegistry
from ollama_engine import translate_with_ollama
from protect import PROTECTED_TOKEN_RE as _PROTECTED_TOKEN_RE
from protect import protect_tokens, restore_tokens
from qa.linter import looks_corrupted as _looks_corrupted
from qa.linter import run_qa_checks


class OfflineTranslator:
    """High-level localization orchestrator preserving the original public API."""

    def __init__(self, config_path: Optional[str] = None) -> None:
        self.registry = RouteRegistry()
        self.argos = ArgosEngine(registry=self.registry)
        self.engines = EngineRegistry(config_path=config_path)
        self.engines.register(self.argos)

    def detect_language(self, text: str) -> Optional[str]:
        """Detects language locally without internet access."""
        clean_text = text.strip()
        if len(clean_text) < 4:
            return None
        try:
            from langdetect import DetectorFactory, detect

            DetectorFactory.seed = 0
            detected_code = detect(clean_text)
            if detected_code.startswith("zh"):
                detected_code = "zh"
            return detected_code if detected_code in REQUESTED_LANGUAGES else None
        except Exception:
            return None

    def _split_into_chunks(self, text: str, max_chars: int = 400) -> List[str]:
        """Splits text preserving paragraphs and sentence boundaries."""
        return self.argos.split_into_chunks(text, max_chars=max_chars)

    def translate(self, text: str, from_code: str, to_code: str) -> Tuple[str, str]:
        """Translates text using the default Argos NMT backend."""
        res = self.argos.translate(text, from_code, to_code)
        return res.text, res.route

    def translate_safe(
        self,
        text: str,
        from_code: str,
        to_code: str,
        preserve_code: bool = True,
        glossary: Optional[Dict[str, str]] = None,
        engine: str = "auto",
        ollama_model: Optional[str] = None,
        tone: str = "Neutral",
    ) -> Tuple[str, str, int]:
        """Translates text with code/token protection + glossary lock using the selected engine.

        When ``engine="auto"`` (default), resolves the best available engine for the language
        pair from ``synapse.toml`` via ``EngineRegistry`` (e.g. ``nllb`` for ``en->mr`` when
        installed, falling back to ``indictrans2`` and then ``argos``).
        """
        t0 = time.perf_counter()

        def _run_backend(payload: str) -> Tuple[str, str]:
            if engine == "ollama":
                if not ollama_model:
                    raise TranslationError("Select an installed local Ollama model to use LLM mode.")
                if from_code == to_code:
                    return payload, "same"
                out_llm = translate_with_ollama(payload, from_code, to_code, ollama_model, tone=tone)
                return out_llm, "ollama"
            if engine == "auto":
                for cand in self.engines.resolve_chain(from_code, to_code):
                    if cand == "argos":
                        return self.translate(payload, from_code, to_code)
                    eng = self.engines.get(cand)
                    if eng is not None and eng.is_available(from_code, to_code):
                        res = eng.translate(payload, from_code, to_code, tone=tone, model=ollama_model)
                        return res.text, f"{cand}:{res.route}"
                return self.translate(payload, from_code, to_code)
            if engine != "argos":
                eng = self.engines.get(engine)
                if eng is not None and eng.is_available(from_code, to_code):
                    res = eng.translate(payload, from_code, to_code, tone=tone, model=ollama_model)
                    return res.text, res.route
            return self.translate(payload, from_code, to_code)

        if not preserve_code and not glossary:
            out, route = _run_backend(text)
            return out, route, max(1, int((time.perf_counter() - t0) * 1000))

        # ICU-aware protection for plural/select expressions with nested braces and '#'
        if preserve_code and has_icu_syntax(text):
            last_route = "direct"

            def _tr_branch(segment: str) -> str:
                nonlocal last_route
                sub_text = segment
                sub_map: Dict[str, str] = {}
                sub_text, sub_map = protect_tokens(sub_text)
                if glossary:
                    sub_text, g_map = apply_glossary_locks(sub_text, glossary, start_index=len(sub_map))
                    sub_map.update(g_map)
                if not sub_text.strip():
                    return segment
                sub_out, last_route = _run_backend(sub_text)
                return restore_tokens(sub_out, sub_map)

            icu_out = translate_icu_message(text, _tr_branch, target_lang=to_code)
            return icu_out, last_route, max(1, int((time.perf_counter() - t0) * 1000))

        working = text
        token_map: Dict[str, str] = {}

        if preserve_code:
            working, token_map = protect_tokens(working)

        if glossary:
            working, glossary_map = apply_glossary_locks(working, glossary, start_index=len(token_map))
            token_map.update(glossary_map)

        if not working.strip():
            return text, "same", max(1, int((time.perf_counter() - t0) * 1000))

        out, route = _run_backend(working)
        restored = restore_tokens(out, token_map)
        return restored, route, max(1, int((time.perf_counter() - t0) * 1000))

    def translate_batch(
        self,
        text: str,
        from_code: str,
        target_codes: List[str],
        preserve_code: bool = True,
        glossary: Optional[Dict[str, str]] = None,
        engine: str = "auto",
        ollama_model: Optional[str] = None,
        tone: str = "Neutral",
    ) -> List[Dict[str, Any]]:
        """Translates one source text into multiple target languages simultaneously."""
        results: List[Dict[str, Any]] = []
        for tgt in target_codes:
            name = REQUESTED_LANGUAGES.get(tgt, tgt)
            try:
                translated, route, elapsed_ms = self.translate_safe(
                    text,
                    from_code,
                    tgt,
                    preserve_code=preserve_code,
                    glossary=glossary,
                    engine=engine,
                    ollama_model=ollama_model,
                    tone=tone,
                )
                qa = run_qa_checks(text, translated, glossary=glossary)
                results.append({
                    "code": tgt,
                    "name": name,
                    "translation": translated,
                    "route": route,
                    "elapsed_ms": elapsed_ms,
                    "qa": qa,
                    "error": None,
                })
            except Exception as ex:
                results.append({
                    "code": tgt,
                    "name": name,
                    "translation": "",
                    "route": "error",
                    "elapsed_ms": 0,
                    "qa": None,
                    "error": str(ex),
                })
        return results

    def translate_json_content(
        self,
        raw_json: str,
        from_code: str,
        to_code: str,
        preserve_code: bool = True,
        glossary: Optional[Dict[str, str]] = None,
        engine: str = "auto",
        ollama_model: Optional[str] = None,
        tone: str = "Neutral",
    ) -> Tuple[str, int, int]:
        """Translates JSON string values recursively while preserving all keys and structure."""
        return _translate_json(
            raw_json,
            lambda s: self.translate_safe(
                s,
                from_code,
                to_code,
                preserve_code=preserve_code,
                glossary=glossary,
                engine=engine,
                ollama_model=ollama_model,
                tone=tone,
            )[0],
        )

    def translate_srt_content(
        self,
        raw_srt: str,
        from_code: str,
        to_code: str,
        preserve_code: bool = True,
        glossary: Optional[Dict[str, str]] = None,
        engine: str = "auto",
        ollama_model: Optional[str] = None,
        tone: str = "Neutral",
    ) -> Tuple[str, int, int]:
        """Translates SRT subtitle dialogue lines while preserving cue indices and timestamps."""
        return _translate_srt(
            raw_srt,
            lambda s: self.translate_safe(
                s,
                from_code,
                to_code,
                preserve_code=preserve_code,
                glossary=glossary,
                engine=engine,
                ollama_model=ollama_model,
                tone=tone,
            )[0],
        )

    def translate_markdown_content(
        self,
        raw_md: str,
        from_code: str,
        to_code: str,
        preserve_code: bool = True,
        glossary: Optional[Dict[str, str]] = None,
        engine: str = "auto",
        ollama_model: Optional[str] = None,
        tone: str = "Neutral",
    ) -> Tuple[str, int, int]:
        """Translates Markdown/plain-text documents preserving fenced code blocks and structure."""
        return _translate_md(
            raw_md,
            lambda s: self.translate_safe(
                s,
                from_code,
                to_code,
                preserve_code=preserve_code,
                glossary=glossary,
                engine=engine,
                ollama_model=ollama_model,
                tone=tone,
            )[0],
        )

    def translate_yaml_content(
        self,
        raw_yaml: str,
        from_code: str,
        to_code: str,
        preserve_code: bool = True,
        glossary: Optional[Dict[str, str]] = None,
        engine: str = "auto",
        ollama_model: Optional[str] = None,
        tone: str = "Neutral",
    ) -> Tuple[str, int, int]:
        """Translates YAML string values recursively while preserving all keys and types."""
        return _translate_yaml(
            raw_yaml,
            lambda s: self.translate_safe(
                s,
                from_code,
                to_code,
                preserve_code=preserve_code,
                glossary=glossary,
                engine=engine,
                ollama_model=ollama_model,
                tone=tone,
            )[0],
        )

    def translate_po_content(
        self,
        raw_po: str,
        from_code: str,
        to_code: str,
        preserve_code: bool = True,
        glossary: Optional[Dict[str, str]] = None,
        engine: str = "auto",
        ollama_model: Optional[str] = None,
        tone: str = "Neutral",
    ) -> Tuple[str, int, int]:
        """Translates gettext ``.po`` catalog entries while preserving metadata and plurals."""
        return _translate_po(
            raw_po,
            lambda s: self.translate_safe(
                s,
                from_code,
                to_code,
                preserve_code=preserve_code,
                glossary=glossary,
                engine=engine,
                ollama_model=ollama_model,
                tone=tone,
            )[0],
            target_lang=to_code,
        )


__all__ = [
    "OfflineTranslator",
    "TranslationError",
    "HI_TO_MR_MAPPING",
    "MR_TO_HI_MAPPING",
    "convert_hindi_to_marathi",
    "convert_marathi_to_hindi",
    "protect_tokens",
    "restore_tokens",
    "_PROTECTED_TOKEN_RE",
    "parse_glossary_text",
    "apply_glossary_locks",
    "run_qa_checks",
    "_looks_corrupted",
]
