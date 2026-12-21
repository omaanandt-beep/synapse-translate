"""
engines/ollama.py
-----------------
Local Ollama LLM translation engine implementing TranslationEngine.
Delegates HTTP generation to the stdlib-only ``ollama_engine`` module.
"""

from typing import Optional

from engines.base import TranslationEngine, TranslationError, TranslationResult
from ollama_engine import DEFAULT_OLLAMA_URL, list_ollama_models, translate_with_ollama


class OllamaEngine(TranslationEngine):
    """Optional local LLM backend powered by Ollama (http://localhost:11434)."""

    name: str = "ollama"

    def __init__(self, base_url: str = DEFAULT_OLLAMA_URL) -> None:
        self.base_url = base_url

    def is_available(self, from_code: str, to_code: str) -> bool:
        """Returns True if the local Ollama daemon has at least one installed model."""
        return bool(list_ollama_models(self.base_url))

    def translate(
        self,
        text: str,
        from_code: str,
        to_code: str,
        *,
        tone: str = "Neutral",
        model: Optional[str] = None,
    ) -> TranslationResult:
        """Translates text via a local Ollama model."""
        if not model:
            raise TranslationError("Select an installed local Ollama model to use LLM mode.")
        if from_code == to_code:
            return TranslationResult(text=text, engine=self.name, route="same")
        output = translate_with_ollama(
            text, from_code, to_code, model, tone=tone, base_url=self.base_url
        )
        return TranslationResult(text=output, engine=self.name, route="ollama", confidence="llm")
