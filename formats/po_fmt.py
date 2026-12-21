"""
formats/po_fmt.py
-----------------
Gettext ``.po`` catalog translation powered by ``polib``.
Preserves comments, source occurrences, flags, and plural forms cleanly.
"""

import time
from typing import Callable, Tuple

import polib

from formats.icu import get_plural_categories


def translate_po_content(
    raw_po: str,
    translate_fn: Callable[[str], str],
    target_lang: str = "en",
) -> Tuple[str, int, int]:
    """Translates gettext ``.po`` entries while preserving metadata and plural slots.

    Args:
        raw_po: UTF-8 ``.po`` file contents.
        translate_fn: Callable translating a single message string.
        target_lang: Target ISO code used to size plural slots from CLDR rules.

    Returns:
        Tuple of ``(translated_po_str, entry_count, elapsed_ms)``.
    """
    t0 = time.perf_counter()
    po = polib.pofile(raw_po)
    n_plurals = len(get_plural_categories(target_lang))
    count = 0

    for entry in po:
        if entry.obsolete:
            continue
        if entry.msgid_plural:
            singular_tr = translate_fn(entry.msgid)
            plural_tr = translate_fn(entry.msgid_plural)
            for idx in range(n_plurals):
                entry.msgstr_plural[idx] = singular_tr if idx == 0 and n_plurals > 1 else plural_tr
            count += 1
        elif entry.msgid:
            entry.msgstr = translate_fn(entry.msgid)
            count += 1

    elapsed_ms = max(1, int((time.perf_counter() - t0) * 1000))
    return str(po), count, elapsed_ms
