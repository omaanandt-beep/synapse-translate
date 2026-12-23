"""Regression tests for Claude code-review fixes (Marathi bridge word boundaries & printf/HTML protection)."""

from engines.marathi_bridge import convert_hindi_to_marathi, convert_marathi_to_hindi
from protect import protect_tokens, restore_tokens
from qa.linter import run_qa_checks


def test_marathi_bridge_whole_word_does_not_corrupt_parivartan():
    """'पर -> वर' must NOT match inside 'परिवर्तन'."""
    out = convert_hindi_to_marathi("अपने परिवर्तन सहेजें")
    assert "वरिवर्तन" not in out
    assert "परिवर्तन" in out


def test_marathi_bridge_replaces_standalone_par():
    """Standalone 'पर' still maps cleanly to 'वर'."""
    out = convert_hindi_to_marathi("स्क्रीन पर क्लिक करें")
    assert " वर " in out


def test_marathi_to_hindi_whole_word_boundary():
    """Short Marathi tokens must not match inside longer Devanagari words."""
    out = convert_marathi_to_hindi("मी मराठी बोलतो")
    assert out.startswith("मैं ")


def test_protect_printf_positional_float_and_html_tags():
    """%.2f, %1$s, %(name)s, and HTML tags must survive protect/restore intact."""
    src = "Total: <b>%.2f</b> for %1$s (%2$d items) — %(note)s <br/>"
    masked, tmap = protect_tokens(src)
    assert "<b>" not in masked
    assert "</b>" not in masked
    assert "%.2f" not in masked
    assert "%1$s" not in masked
    assert "%2$d" not in masked
    assert "%(note)s" not in masked
    assert "<br/>" not in masked
    assert restore_tokens(masked, tmap) == src


def test_qa_catches_missing_html_and_printf_tokens():
    """QA linter shares PROTECTED_TOKEN_RE and must flag dropped HTML/printf tokens."""
    src = "Save <b>%1$s</b> (%.2f MB)"
    qa_bad = run_qa_checks(src, "सेव करें (MB)")
    assert qa_bad["status"] == "FAIL"
    assert any("<b>" in i or "%1$s" in i or "%.2f" in i for i in qa_bad["issues"])

    qa_ok = run_qa_checks(src, "सेव <b>%1$s</b> (%.2f MB)")
    assert qa_ok["status"] == "PASS"


def test_normal_percentages_are_not_treated_as_printf():
    """'50% discount' and '100% secure' must remain untouched by protect_tokens."""
    for text in ("50% discount today", "100% secure and offline", "Save 25% on Pro"):
        masked, tmap = protect_tokens(text)
        assert masked == text
        assert tmap == {}

