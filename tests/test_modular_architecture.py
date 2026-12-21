"""
tests/test_modular_architecture.py
----------------------------------
Unit tests covering the modular split:
- engines/registry.py & synapse.toml routing
- engines/indictrans2.py availability & error handling
- engines/marathi_bridge.py low-confidence fallback labeling
- eval/ui_strings.jsonl schema & count (200 strings)
"""

import json
import os

import pytest

from engines.argos import ArgosEngine
from engines.base import TranslationError
from engines.indictrans2 import IndicTrans2Engine
from engines.nllb import NLLBEngine
from engines.registry import EngineRegistry, load_routing_config


def test_engine_registry_loads_default_and_custom_toml(tmp_path):
    reg = EngineRegistry()
    assert "argos" in reg.names()
    assert "ollama" in reg.names()
    assert "indictrans2" in reg.names()
    assert "nllb" in reg.names()

    toml_file = tmp_path / "synapse.toml"
    toml_file.write_text(
        '[routing]\ndefault = "argos"\n\n'
        '[routing.pairs]\n"en->mr" = "indictrans2"\n\n'
        '[routing.fallbacks]\n"en->mr" = ["ollama", "argos"]\n',
        encoding="utf-8",
    )
    cfg = load_routing_config(str(toml_file))
    assert cfg["pairs"]["en->mr"] == "indictrans2"
    custom_reg = EngineRegistry(config_path=str(toml_file))
    assert custom_reg.resolve_chain("en", "mr") == ["indictrans2", "ollama", "argos"]
    assert custom_reg.resolve_chain("en", "es") == ["argos"]


def test_indictrans2_unsupported_pair_raises():
    eng = IndicTrans2Engine()
    assert eng.is_available("fr", "de") is False
    with pytest.raises(TranslationError, match="does not support"):
        eng.translate("Bonjour", "fr", "de")


def test_indictrans2_is_available_without_cache_or_token(monkeypatch):
    eng = IndicTrans2Engine()
    monkeypatch.delenv("HF_TOKEN", raising=False)
    monkeypatch.setattr(eng, "_is_cached_locally", lambda: False)
    assert eng.is_available("en", "mr") is False


def test_nllb_unsupported_pair_raises():
    eng = NLLBEngine()
    with pytest.raises(TranslationError, match="does not support"):
        eng.translate("Hello", "xx", "yy")


def test_argos_marathi_bridge_labeled_low_confidence_fallback():
    argos = ArgosEngine()
    res = argos.translate("शुभ प्रभात", "hi", "mr")
    assert res.confidence == "low-confidence-fallback"
    assert res.text == "शुभ सकाळ"


def test_ui_strings_eval_dataset_has_200_entries():
    ui_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "eval", "ui_strings.jsonl")
    assert os.path.exists(ui_path)
    rows = [json.loads(line) for line in open(ui_path, encoding="utf-8") if line.strip()]
    assert len(rows) == 200
    assert all("source" in r and "id" in r and "category" in r for r in rows)
