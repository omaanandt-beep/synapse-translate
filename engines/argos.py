"""
engines/argos.py
----------------
Argos Translate (OpenNMT + CTranslate2) local neural translation engine.
Includes direct CTranslate2 auto-recovery when Argos's wrapper emits repetition loops,
plus a clearly labeled low-confidence dictionary fallback for Marathi (`mr`).
"""

import os
import re
from typing import Any, Dict, List, Optional, Tuple

from engines.base import TranslationEngine, TranslationError, TranslationResult
from engines.marathi_bridge import convert_hindi_to_marathi, convert_marathi_to_hindi
from language_routes import REQUESTED_LANGUAGES, RouteRegistry
from qa.linter import looks_corrupted


class ArgosEngine(TranslationEngine):
    """On-device Argos Translate backend with CTranslate2 corruption recovery."""

    name: str = "argos"

    def __init__(self, registry: Optional[RouteRegistry] = None) -> None:
        self.registry = registry or RouteRegistry()
        self._ct2_cache: Dict[Tuple[str, str], Tuple[Any, Any]] = {}

    def is_available(self, from_code: str, to_code: str) -> bool:
        """Returns True if Argos (or the Marathi bridge over Hindi) can handle the pair."""
        if from_code == to_code:
            return True
        if to_code == "mr":
            return from_code == "hi" or self.registry.check_route(from_code, "hi") in ("direct", "pivot")
        if from_code == "mr":
            return to_code == "hi" or self.registry.check_route("hi", to_code) in ("direct", "pivot")
        return self.registry.check_route(from_code, to_code) in ("direct", "pivot")

    @staticmethod
    def split_into_chunks(text: str, max_chars: int = 400) -> List[str]:
        """Splits text preserving paragraphs and sentence boundaries."""
        paragraphs = text.split("\n")
        chunks: List[str] = []

        for para in paragraphs:
            if not para.strip():
                chunks.append("")
                continue

            sentences = re.split(r'(?<=[.?!।\n])\s+', para)
            current_chunk = ""

            for sentence in sentences:
                if len(current_chunk) + len(sentence) + 1 <= max_chars:
                    current_chunk = f"{current_chunk} {sentence}".strip() if current_chunk else sentence
                else:
                    if current_chunk:
                        chunks.append(current_chunk)
                    current_chunk = sentence

            if current_chunk:
                chunks.append(current_chunk)

            chunks.append("\n__PARA_BREAK__\n")

        if chunks and chunks[-1] == "\n__PARA_BREAK__\n":
            chunks.pop()

        return chunks

    def _translate_direct_ct2(self, text: str, from_code: str, to_code: str) -> Optional[str]:
        """Direct CTranslate2 fallback bypassing Argos's wrapper on repetition loops."""
        import argostranslate.package
        import ctranslate2

        key = (from_code, to_code)
        if key not in self._ct2_cache:
            pkg = next(
                (p for p in argostranslate.package.get_installed_packages()
                 if p.from_code == from_code and p.to_code == to_code),
                None,
            )
            if not pkg:
                return None
            model_dir = os.path.join(str(pkg.package_path), "model")
            if not os.path.isdir(model_dir):
                return None
            self._ct2_cache[key] = (ctranslate2.Translator(model_dir), pkg.tokenizer)

        ct2_translator, tokenizer = self._ct2_cache[key]
        tokens = tokenizer.encode(text)
        res = ct2_translator.translate_batch([tokens], beam_size=4)
        if not res or not res[0].hypotheses:
            return None
        return tokenizer.decode(res[0].hypotheses[0]).strip()

    def _translate_direct(self, text: str, from_code: str, to_code: str) -> str:
        """Translates a single segment using an installed direct Argos neural model."""
        import argostranslate.translate
        installed_langs = argostranslate.translate.get_installed_languages()
        from_lang = next((l for l in installed_langs if l.code == from_code), None)
        to_lang = next((l for l in installed_langs if l.code == to_code), None)

        if not from_lang or not to_lang:
            raise TranslationError(f"Model files for {from_code} or {to_code} are not loaded.")

        translation = from_lang.get_translation(to_lang)
        if not translation:
            raise TranslationError(f"No direct translation model found for {from_code} -> {to_code}.")

        result = translation.translate(text)
        if looks_corrupted(result):
            fallback = self._translate_direct_ct2(text, from_code, to_code)
            if fallback and not looks_corrupted(fallback):
                return fallback
        return result

    def translate(
        self,
        text: str,
        from_code: str,
        to_code: str,
        *,
        tone: str = "Neutral",
        model: Optional[str] = None,
    ) -> TranslationResult:
        """Translates text via Argos NMT (with low-confidence fallback bridge for Marathi)."""
        if not text or not text.strip():
            raise TranslationError("Input text is empty or contains only whitespace.")

        if from_code == to_code:
            return TranslationResult(text=text, engine=self.name, route="same")

        # Low-confidence fallback path TO Marathi ('mr')
        if to_code == "mr":
            if from_code == "hi":
                return TranslationResult(
                    text=convert_hindi_to_marathi(text),
                    engine=self.name,
                    route="direct",
                    confidence="low-confidence-fallback",
                )
            hi_res = self.translate(text, from_code, "hi")
            return TranslationResult(
                text=convert_hindi_to_marathi(hi_res.text),
                engine=self.name,
                route="direct",
                confidence="low-confidence-fallback",
            )

        # Low-confidence fallback path FROM Marathi ('mr')
        if from_code == "mr":
            hi_text = convert_marathi_to_hindi(text)
            if to_code == "hi":
                return TranslationResult(
                    text=hi_text,
                    engine=self.name,
                    route="direct",
                    confidence="low-confidence-fallback",
                )
            result = self.translate(hi_text, "hi", to_code)
            return TranslationResult(
                text=result.text,
                engine=self.name,
                route="pivot",
                confidence="low-confidence-fallback",
            )

        # Standard Neural Machine Translation
        self.registry.refresh()
        route_type = self.registry.check_route(from_code, to_code)
        if route_type == "unsupported":
            from_name = REQUESTED_LANGUAGES.get(from_code, from_code)
            to_name = REQUESTED_LANGUAGES.get(to_code, to_code)
            raise TranslationError(
                f"No offline translation route available from {from_name} ({from_code}) to {to_name} ({to_code})."
            )

        chunks = self.split_into_chunks(text)
        translated_parts: List[str] = []

        for chunk in chunks:
            if chunk == "\n__PARA_BREAK__\n":
                translated_parts.append("\n")
                continue
            if not chunk.strip():
                continue

            if route_type == "direct":
                part = self._translate_direct(chunk, from_code, to_code)
            elif route_type == "pivot":
                mid_text = self._translate_direct(chunk, from_code, "en")
                part = self._translate_direct(mid_text, "en", to_code)
            else:
                raise TranslationError(f"Unknown route type: {route_type}")

            translated_parts.append(part)

        final_text = " ".join(translated_parts).replace(" \n ", "\n").replace("\n ", "\n").strip()
        return TranslationResult(text=final_text, engine=self.name, route=route_type)
