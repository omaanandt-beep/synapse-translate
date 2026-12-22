"""
tests/test_formats_icu_po_yaml.py
---------------------------------
16+ edge-case tests for ICU MessageFormat plurals, gettext .po, and YAML localization.
"""

import polib
import yaml

from formats.icu import get_plural_categories, has_icu_syntax, translate_icu_message
from formats.po_fmt import translate_po_content
from formats.yaml_fmt import translate_yaml_content
from translator import OfflineTranslator


def _stub(text: str) -> str:
    return f"TR({text})"


# --- ICU MessageFormat Edge Cases (12 tests) ---

def test_icu_detects_plural_and_select():
    assert has_icu_syntax("{n, plural, one {# file} other {# files}}") is True
    assert has_icu_syntax("{g, select, male {He} other {They}}") is True
    assert has_icu_syntax("{r, selectordinal, one {#st} other {#th}}") is True
    assert has_icu_syntax("Hello {user}!") is False


def test_icu_cldr_plural_categories():
    assert get_plural_categories("en") == ["one", "other"]
    assert get_plural_categories("hi") == ["one", "other"]
    assert get_plural_categories("mr") == ["one", "other"]
    assert get_plural_categories("ru") == ["one", "few", "many", "other"]
    assert get_plural_categories("ar") == ["zero", "one", "two", "few", "many", "other"]
    assert get_plural_categories("ja") == ["other"]


def test_icu_basic_plural_preserves_braces_and_hash():
    msg = "{count, plural, one {# item} other {# items}}"
    out = translate_icu_message(msg, _stub, target_lang="hi")
    assert out.startswith("{count, plural, ")
    assert "one {" in out and "other {" in out
    assert "#" in out


def test_icu_exact_zero_selector_preserved():
    msg = "{count, plural, =0 {No files} one {# file} other {# files}}"
    out = translate_icu_message(msg, _stub, target_lang="en")
    assert "=0 {" in out
    assert "one {" in out
    assert "other {" in out


def test_icu_russian_adds_missing_cldr_categories():
    msg = "{n, plural, one {# day} other {# days}}"
    out = translate_icu_message(msg, _stub, target_lang="ru")
    for cat in ("one", "few", "many", "other"):
        assert f"{cat} {{" in out


def test_icu_arabic_adds_all_six_cldr_categories():
    msg = "{n, plural, one {# book} other {# books}}"
    out = translate_icu_message(msg, _stub, target_lang="ar")
    for cat in ("zero", "one", "two", "few", "many", "other"):
        assert f"{cat} {{" in out


def test_icu_japanese_keeps_other_category():
    msg = "{n, plural, one {# item} other {# items}}"
    out = translate_icu_message(msg, _stub, target_lang="ja")
    assert "other {" in out


def test_icu_offset_preserved():
    msg = "{n, plural, offset:1 =0 {Nobody} one {One other} other {# others}}"
    out = translate_icu_message(msg, _stub, target_lang="en")
    assert "offset:1 " in out
    assert "=0 {" in out
    assert "#" in out


def test_icu_nested_select_and_plural():
    msg = "{gender, select, female {{count, plural, one {She has # task} other {She has # tasks}}} other {{count, plural, one {They have # task} other {They have # tasks}}}}"
    out = translate_icu_message(msg, _stub, target_lang="hi")
    assert out.startswith("{gender, select, female {")
    assert "{count, plural," in out
    assert "#" in out


def test_icu_preserves_simple_var_alongside_plural():
    msg = "Hello {user}, {count, plural, one {you have # alert} other {you have # alerts}}."
    out = translate_icu_message(msg, _stub, target_lang="es")
    assert "{user}" in out
    assert "{count, plural," in out


def test_icu_unbalanced_brace_does_not_crash():
    msg = "{count, plural, one {# item} other {# items}"
    out = translate_icu_message(msg, _stub, target_lang="en")
    assert "count, plural" in out


def test_icu_via_translator_safe_protects_inner_tokens(monkeypatch):
    tr = OfflineTranslator()
    monkeypatch.setattr(tr, "translate", lambda text, src, tgt: (f"[{tgt}] {text}", "direct"))
    msg = "{count, plural, one {# file for {user}} other {# files for {user}}}"
    out, _, _ = tr.translate_safe(msg, "en", "hi", preserve_code=True)
    assert "{count, plural," in out
    assert "{user}" in out
    assert "#" in out


# --- YAML Edge Cases (3 tests) ---

def test_yaml_preserves_keys_types_and_lists():
    raw = (
        "app:\n"
        "  title: Welcome {user}\n"
        "  enabled: true\n"
        "  retries: 3\n"
        "  empty: null\n"
        "items:\n"
        "  - Save changes\n"
        "  - Cancel\n"
    )
    out, count, _ = translate_yaml_content(raw, _stub)
    parsed = yaml.safe_load(out)
    assert count == 3
    assert parsed["app"]["title"] == "TR(Welcome {user})"
    assert parsed["app"]["enabled"] is True
    assert parsed["app"]["retries"] == 3
    assert parsed["app"]["empty"] is None
    assert parsed["items"] == ["TR(Save changes)", "TR(Cancel)"]


def test_yaml_whitespace_only_string_skipped():
    raw = "a: '   '\nb: Hello\n"
    out, count, _ = translate_yaml_content(raw, _stub)
    parsed = yaml.safe_load(out)
    assert count == 1
    assert parsed["a"] == "   "
    assert parsed["b"] == "TR(Hello)"


def test_yaml_nested_via_translator(monkeypatch):
    tr = OfflineTranslator()
    monkeypatch.setattr(tr, "translate", lambda text, src, tgt: (f"{tgt}:{text}", "direct"))
    out, count, _ = tr.translate_yaml_content("greet: Hi {name}\n", "en", "es")
    assert count == 1
    assert yaml.safe_load(out)["greet"] == "es:Hi {name}"


# --- Gettext PO Edge Cases (3 tests) ---

def test_po_translates_entries_and_preserves_comments():
    raw = (
        'msgid ""\n'
        'msgstr ""\n'
        '"Content-Type: text/plain; charset=UTF-8\\n"\n\n'
        '#. Greeting shown on home\n'
        '#: src/App.tsx:10\n'
        'msgid "Hello world"\n'
        'msgstr ""\n'
    )
    out, count, _ = translate_po_content(raw, _stub, target_lang="hi")
    parsed = polib.pofile(out)
    assert count == 1
    entry = parsed.find("Hello world")
    assert entry is not None
    assert entry.msgstr == "TR(Hello world)"
    assert "Greeting shown on home" in entry.comment


def test_po_handles_russian_plural_slots():
    raw = (
        'msgid "%d file"\n'
        'msgid_plural "%d files"\n'
        'msgstr[0] ""\n'
        'msgstr[1] ""\n'
    )
    out, count, _ = translate_po_content(raw, _stub, target_lang="ru")
    parsed = polib.pofile(out)
    assert count == 1
    entry = parsed[0]
    assert len(entry.msgstr_plural) == 4  # CLDR ru: one/few/many/other
    assert entry.msgstr_plural[0] == "TR(%d file)"
    assert entry.msgstr_plural[3] == "TR(%d files)"


def test_po_via_translator(monkeypatch):
    tr = OfflineTranslator()
    monkeypatch.setattr(tr, "translate", lambda text, src, tgt: (f"{tgt}:{text}", "direct"))
    raw = 'msgid "Open {file}"\nmsgstr ""\n'
    out, count, _ = tr.translate_po_content(raw, "en", "mr", engine="argos")
    assert count == 1
    assert polib.pofile(out).find("Open {file}").msgstr == "mr:Open {file}"
