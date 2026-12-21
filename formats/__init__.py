"""Structure-preserving file format translators (.json, .srt, .md/.txt, .yaml, .po, ICU)."""

from formats.icu import get_plural_categories, has_icu_syntax, translate_icu_message
from formats.json_fmt import translate_json_content
from formats.markdown_fmt import translate_markdown_content
from formats.po_fmt import translate_po_content
from formats.srt_fmt import translate_srt_content
from formats.yaml_fmt import translate_yaml_content

__all__ = [
    "translate_json_content",
    "translate_srt_content",
    "translate_markdown_content",
    "translate_po_content",
    "translate_yaml_content",
    "translate_icu_message",
    "has_icu_syntax",
    "get_plural_categories",
]
