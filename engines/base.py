"""
engines/base.py
---------------
Abstract base interface shared by all SynapseTranslate translation engines.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional


class TranslationError(Exception):
    """Raised for invalid inputs, unavailable models, or missing translation routes."""


@dataclass(frozen=True)
class TranslationResult:
    """Structured translation output returned by engine implementations."""

    text: str
    engine: str
    route: str
    confidence: str = "standard"


class TranslationEngine(ABC):
    """Base interface implemented by Argos, Ollama, IndicTrans2, and future engines."""

    name: str = "base"

    @abstractmethod
    def is_available(self, from_code: str, to_code: str) -> bool:
        """Returns True if this engine can currently translate ``from_code -> to_code``."""

    @abstractmethod
    def translate(
        self,
        text: str,
        from_code: str,
        to_code: str,
        *,
        tone: str = "Neutral",
        model: Optional[str] = None,
    ) -> TranslationResult:
        """Translates ``text`` from ``from_code`` to ``to_code``."""
