"""
tests/test_translator.py
------------------------
Unit tests for OfflineTranslator logic, validation, chunking, and language detection.
"""

import json
import pytest
from translator import (
    OfflineTranslator,
    TranslationError,
    _looks_corrupted,
    apply_glossary_locks,
    parse_glossary_text,
    protect_tokens,
    restore_tokens,
    run_qa_checks,
)


@pytest.fixture
def translator():
    return OfflineTranslator()


def test_empty_or_whitespace_input(translator):
    """Empty or whitespace-only inputs should raise TranslationError gracefully."""
    with pytest.raises(TranslationError, match="empty or contains only whitespace"):
        translator.translate("", "en", "hi")

    with pytest.raises(TranslationError, match="empty or contains only whitespace"):
        translator.translate("   \n\t  ", "en", "hi")


def test_identical_source_and_target(translator):
    """Translating identical source and target should return original text without error."""
    text = "Hello world! This is a test."
    result, route = translator.translate(text, "en", "en")
    assert result == text
    assert route == "same"


def test_chunking_preserves_paragraphs(translator):
    """Ensure chunking retains paragraph breaks."""
    text = "First paragraph here.\n\nSecond paragraph here."
    chunks = translator._split_into_chunks(text, max_chars=100)
    assert any(c == "\n__PARA_BREAK__\n" for c in chunks)


def test_local_language_detection(translator):
    """Test offline language detection for distinct scripts."""
    # Hindi in Devanagari script
    detected_hi = translator.detect_language("यह एक परीक्षण वाक्य है जो भाषा का पता लगाता है।")
    assert detected_hi == "hi"

    # Spanish sentence
    detected_es = translator.detect_language("Este es un texto en idioma español para verificar.")
    assert detected_es == "es"

    # Extremely short string should return None (avoid false guessing)
    assert translator.detect_language("hi") is None


def test_protect_and_restore_tokens():
    """Code blocks, inline code, URLs, emails, and template vars must survive round-trip."""
    sample = "Hi {user}, run `npm start` or visit https://example.com or email dev@site.io"
    protected, token_map = protect_tokens(sample)
    assert "{user}" not in protected
    assert "`npm start`" not in protected
    assert "https://example.com" not in protected
    assert "dev@site.io" not in protected

    # Simulate a translator that lowercases/spaces a placeholder
    noisy = protected.replace("ZXQ0XZ", "zxq 0 xz")
    restored = restore_tokens(noisy, token_map)
    assert restored == sample


def test_translate_json_preserves_keys_and_types(translator, monkeypatch):
    """JSON localization must translate only string values and keep keys/numbers/booleans intact."""
    monkeypatch.setattr(translator, "translate", lambda text, src, tgt: (f"[{tgt}] {text}", "direct"))
    raw = json.dumps({"greeting": "Hello {name}", "meta": {"version": 2, "active": True}})
    out_str, count, elapsed = translator.translate_json_content(raw, "en", "hi")
    parsed = json.loads(out_str)
    assert count == 1
    assert elapsed >= 1
    assert parsed["greeting"] == "[hi] Hello {name}"
    assert parsed["meta"] == {"version": 2, "active": True}


def test_translate_srt_preserves_timestamps(translator, monkeypatch):
    """SRT subtitle translation must preserve cue numbers and exact timestamps."""
    monkeypatch.setattr(translator, "translate", lambda text, src, tgt: (f"[{tgt}] {text}", "direct"))
    srt = "1\n00:00:01,000 --> 00:00:04,000\nHello world\n\n2\n00:00:05,000 --> 00:00:08,000\nWelcome back"
    out_srt, cues, elapsed = translator.translate_srt_content(srt, "en", "es")
    assert cues == 2
    assert elapsed >= 1
    assert "00:00:01,000 --> 00:00:04,000" in out_srt
    assert "[es] Hello world" in out_srt
    assert "[es] Welcome back" in out_srt


def test_translate_markdown_skips_code_fences(translator, monkeypatch):
    """Markdown translation must preserve fenced code blocks verbatim."""
    monkeypatch.setattr(translator, "translate", lambda text, src, tgt: (f"[{tgt}] {text}", "direct"))
    md = "# Title\n\n```python\nprint('hello')\n```\n\nBody text"
    out_md, blocks, _ = translator.translate_markdown_content(md, "en", "fr")
    assert blocks == 2
    assert "# [fr] Title" in out_md
    assert "print('hello')" in out_md
    assert "[fr] print" not in out_md
    assert "[fr] Body text" in out_md


def test_translate_batch(translator, monkeypatch):
    """Batch broadcast should return results for every requested target language."""
    monkeypatch.setattr(translator, "translate", lambda text, src, tgt: (f"{tgt}:{text}", "direct"))
    results = translator.translate_batch("Hi {user}", "en", ["hi", "es"])
    assert len(results) == 2
    assert results[0]["translation"] == "hi:Hi {user}"
    assert results[1]["translation"] == "es:Hi {user}"
    assert all(r["error"] is None for r in results)


def test_glossary_parse_and_lock(translator, monkeypatch):
    """Glossary lock must enforce brand/domain terms inside translated output."""
    glossary = parse_glossary_text("# comment\nSynapseTranslate = SynapseTranslate\nCheckout => भुगतान")
    assert glossary == {"SynapseTranslate": "SynapseTranslate", "Checkout": "भुगतान"}

    monkeypatch.setattr(translator, "translate", lambda text, src, tgt: (f"translated {text}", "direct"))
    out, _, _ = translator.translate_safe(
        "Open SynapseTranslate and finish Checkout",
        "en",
        "hi",
        preserve_code=True,
        glossary=glossary,
    )
    assert "SynapseTranslate" in out
    assert "भुगतान" in out


def test_qa_checks_detect_missing_tokens_and_glossary():
    """QA linter must catch missing variables/glossary locks and pass clean outputs."""
    ok = run_qa_checks("Hi {name} on SynapseTranslate", "नमस्ते {name} SynapseTranslate", {"SynapseTranslate": "SynapseTranslate"})
    assert ok["status"] == "PASS"
    assert ok["score"] == 100

    bad = run_qa_checks("Hi {name} on SynapseTranslate", "नमस्ते दुनिया", {"SynapseTranslate": "SynapseTranslate"})
    assert bad["status"] in ("WARN", "FAIL")
    assert bad["score"] < 100
    assert any("token" in i.lower() for i in bad["issues"])
    assert any("glossary" in i.lower() for i in bad["issues"])


def test_looks_corrupted_detects_repetition_loops():
    """Corrupted Argos wrapper outputs must trigger direct CTranslate2 recovery."""
    assert _looks_corrupted("mainstremainstremainstremainstremainstremains@@") is True
    assert _looks_corrupted("   ") is True
    assert _looks_corrupted("Hello, this project works without Internet connection.") is False

