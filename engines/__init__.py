"""Pluggable translation engines package with per-language routing."""

from engines.argos import ArgosEngine
from engines.base import TranslationEngine, TranslationError, TranslationResult
from engines.indictrans2 import IndicTrans2Engine
from engines.ollama import OllamaEngine
from engines.registry import EngineRegistry, load_routing_config

__all__ = [
    "TranslationEngine",
    "TranslationError",
    "TranslationResult",
    "ArgosEngine",
    "IndicTrans2Engine",
    "OllamaEngine",
    "EngineRegistry",
    "load_routing_config",
]
