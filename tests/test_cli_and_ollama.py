"""
tests/test_cli_and_ollama.py
----------------------------
Unit tests for Ollama backend helpers and Developer CLI argument parsing & execution.
"""

import json
import pytest

import cli
import ollama_engine
from translator import OfflineTranslator


def test_get_preferred_model_picks_multilingual_first():
    models = ["codellama:7b", "gemma2:2b", "qwen2.5:3b"]
    assert ollama_engine.get_preferred_model(models) == "qwen2.5:3b"
    assert ollama_engine.get_preferred_model([]) is None


def test_ollama_backend_path_in_translate_safe(monkeypatch):
    tr = OfflineTranslator()
    captured = {}

    def fake_ollama(text, from_code, to_code, model, tone="Neutral"):
        captured["text"] = text
        captured["model"] = model
        captured["tone"] = tone
        return f"¡Hola {text}!"

    monkeypatch.setattr("translator.translate_with_ollama", fake_ollama)
    out, route, elapsed = tr.translate_safe(
        "Welcome {user}!",
        "en",
        "es",
        preserve_code=True,
        engine="ollama",
        ollama_model="qwen2.5:3b",
        tone="Formal",
    )
    assert route == "ollama"
    assert elapsed >= 1
    assert "{user}" in out
    assert "{user}" not in captured["text"]
    assert captured["tone"] == "Formal"


def test_cli_translate_json_output_and_exit_code(monkeypatch, capsys):
    def fake_translate(self, text, from_code, to_code):
        return f"[{to_code}] {text}", "direct"

    monkeypatch.setattr(OfflineTranslator, "translate", fake_translate)
    code = cli.main(["translate", "Hello {name}", "--from", "en", "--to", "es,fr", "--json", "--qa"])
    assert code == 0
    payload = json.loads(capsys.readouterr().out)
    assert len(payload) == 2
    assert payload[0]["translation"] == "[es] Hello {name}"
    assert payload[0]["qa"]["status"] == "PASS"


def test_cli_file_json_localization(tmp_path, monkeypatch):
    def fake_translate(self, text, from_code, to_code):
        return f"[{to_code}] {text}", "direct"

    monkeypatch.setattr(OfflineTranslator, "translate", fake_translate)
    in_file = tmp_path / "en.json"
    out_file = tmp_path / "es.json"
    in_file.write_text(json.dumps({"greet": "Hi {user}", "count": 3}), encoding="utf-8")

    code = cli.main(["file", str(in_file), "--from", "en", "--to", "es", "--out", str(out_file), "--qa"])
    assert code == 0
    parsed = json.loads(out_file.read_text(encoding="utf-8"))
    assert parsed == {"greet": "[es] Hi {user}", "count": 3}
