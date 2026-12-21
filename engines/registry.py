"""
engines/registry.py
-------------------
Per-language engine registry configured via ``synapse.toml``.
Resolves the preferred TranslationEngine and ordered fallback chain for any pair.
"""

import os
from typing import Any, Dict, List, Optional

from engines.argos import ArgosEngine
from engines.base import TranslationEngine
from engines.indictrans2 import IndicTrans2Engine
from engines.nllb import NLLBEngine
from engines.ollama import OllamaEngine

try:
    import tomllib  # Python 3.11+
except ImportError:  # pragma: no cover
    tomllib = None  # type: ignore[assignment]

DEFAULT_CONFIG_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "synapse.toml")


def load_routing_config(config_path: Optional[str] = None) -> Dict[str, Any]:
    """Loads per-language routing rules from ``synapse.toml`` with safe defaults."""
    path = config_path or DEFAULT_CONFIG_PATH
    defaults: Dict[str, Any] = {
        "default": "argos",
        "pairs": {},
        "fallbacks": {},
    }
    if not os.path.exists(path) or tomllib is None:
        return defaults
    try:
        with open(path, "rb") as f:
            data = tomllib.load(f)
        routing = data.get("routing", {})
        return {
            "default": routing.get("default", "argos"),
            "pairs": dict(routing.get("pairs", {})),
            "fallbacks": {k: list(v) for k, v in routing.get("fallbacks", {}).items()},
        }
    except Exception:
        return defaults


class EngineRegistry:
    """Manages registered translation engines and per-language routing via ``synapse.toml``."""

    def __init__(self, config_path: Optional[str] = None) -> None:
        self.config = load_routing_config(config_path)
        self._engines: Dict[str, TranslationEngine] = {}
        self.register(ArgosEngine())
        self.register(OllamaEngine())
        self.register(IndicTrans2Engine())
        self.register(NLLBEngine())

    def register(self, engine: TranslationEngine) -> None:
        """Registers a TranslationEngine implementation by its ``name``."""
        self._engines[engine.name] = engine

    def get(self, name: str) -> Optional[TranslationEngine]:
        """Returns a registered engine by name, or None if not registered."""
        return self._engines.get(name)

    def names(self) -> List[str]:
        """Lists all registered engine names."""
        return list(self._engines.keys())

    def resolve_chain(self, from_code: str, to_code: str, preferred: Optional[str] = None) -> List[str]:
        """Returns ordered engine names to try for ``from_code -> to_code``."""
        pair_key = f"{from_code}->{to_code}"
        if preferred:
            chain = [preferred]
        elif pair_key in self.config["pairs"]:
            chain = [self.config["pairs"][pair_key]]
        elif to_code in self.config["pairs"]:
            chain = [self.config["pairs"][to_code]]
        else:
            chain = [self.config["default"]]

        for fb in self.config["fallbacks"].get(pair_key, []):
            if fb not in chain:
                chain.append(fb)
        if "argos" not in chain:
            chain.append("argos")
        return chain
