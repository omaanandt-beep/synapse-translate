"""
formats/icu.py
--------------
ICU MessageFormat parser & translator supporting:
- ``plural``, ``select``, and ``selectordinal`` blocks
- Nested ICU blocks and nested ``{var}`` placeholders
- ``#`` pound sign preservation inside plural branches
- CLDR target-language plural categories (en, hi, mr, ru, ar, ja, zh, ko, etc.)
"""

import re
from typing import Callable, Dict, List, Tuple

# CLDR cardinal plural categories per target language
CLDR_PLURAL_CATEGORIES: Dict[str, List[str]] = {
    "en": ["one", "other"],
    "hi": ["one", "other"],
    "mr": ["one", "other"],
    "es": ["one", "other"],
    "fr": ["one", "other"],
    "de": ["one", "other"],
    "it": ["one", "other"],
    "pt": ["one", "other"],
    "bn": ["one", "other"],
    "ur": ["one", "other"],
    "tr": ["one", "other"],
    "ru": ["one", "few", "many", "other"],
    "ar": ["zero", "one", "two", "few", "many", "other"],
    "zh": ["other"],
    "ja": ["other"],
    "ko": ["other"],
}

_ICU_HEADER_RE = re.compile(
    r'^\s*([a-zA-Z_][a-zA-Z0-9_]*)\s*,\s*(plural|select|selectordinal)\s*,\s*(.*)\Z',
    re.DOTALL,
)
_SELECTOR_RE = re.compile(r'^\s*(=\d+|[a-zA-Z_][a-zA-Z0-9_-]*)\s*\{', re.DOTALL)


def get_plural_categories(lang_code: str) -> List[str]:
    """Returns CLDR cardinal plural categories for ``lang_code``."""
    return list(CLDR_PLURAL_CATEGORIES.get(lang_code.lower(), ["one", "other"]))


def has_icu_syntax(text: str) -> bool:
    """Returns True if ``text`` appears to contain an ICU plural/select expression."""
    return bool(re.search(r'\{\s*[a-zA-Z_][a-zA-Z0-9_]*\s*,\s*(?:plural|select|selectordinal)\s*,', text))


def _find_matching_brace(text: str, open_idx: int) -> int:
    """Finds the index of the closing ``}`` matching ``text[open_idx] == '{'``."""
    depth = 0
    for i in range(open_idx, len(text)):
        if text[i] == "{":
            depth += 1
        elif text[i] == "}":
            depth -= 1
            if depth == 0:
                return i
    return -1


def _parse_branches(body: str) -> Tuple[Optional_str, List[Tuple[str, str]]]:  # type: ignore[name-defined]
    """Parses optional ``offset:N`` and ``selector {branch}`` entries inside an ICU block."""
    offset_prefix = None
    pos = 0
    offset_match = re.match(r'^\s*(offset:\s*\d+)\s*', body)
    if offset_match:
        offset_prefix = offset_match.group(1)
        pos = offset_match.end()

    branches: List[Tuple[str, str]] = []
    while pos < len(body):
        remaining = body[pos:]
        if not remaining.strip():
            break
        m = _SELECTOR_RE.match(remaining)
        if not m:
            break
        selector = m.group(1)
        brace_open = pos + m.end() - 1
        brace_close = _find_matching_brace(body, brace_open)
        if brace_close == -1:
            break
        branch_text = body[brace_open + 1 : brace_close]
        branches.append((selector, branch_text))
        pos = brace_close + 1
    return offset_prefix, branches


Optional_str = str | None


def _translate_segment_preserving_hash(text: str, translate_fn: Callable[[str], str]) -> str:
    """Translates plain text while preserving ``#`` and simple ``{var}`` placeholders."""
    if not text.strip():
        return text
    has_hash = "#" in text
    working = text.replace("#", "Z999Z") if has_hash else text
    translated = translate_fn(working)
    if has_hash:
        translated = re.sub(r'z\s*999\s*z', "#", translated, flags=re.IGNORECASE)
        if "#" not in translated:
            translated = f"# {translated}"
    return translated


def translate_icu_message(
    message: str,
    translate_fn: Callable[[str], str],
    target_lang: str = "en",
) -> str:
    """Recursively translates an ICU MessageFormat string preserving selectors, braces, and ``#``."""
    if not has_icu_syntax(message):
        return translate_fn(message)

    out_parts: List[str] = []
    pos = 0
    while pos < len(message):
        brace_open = message.find("{", pos)
        if brace_open == -1:
            tail = message[pos:]
            if tail.strip():
                out_parts.append(_translate_segment_preserving_hash(tail, translate_fn))
            else:
                out_parts.append(tail)
            break

        lead = message[pos:brace_open]
        if lead.strip():
            out_parts.append(_translate_segment_preserving_hash(lead, translate_fn))
        else:
            out_parts.append(lead)

        brace_close = _find_matching_brace(message, brace_open)
        if brace_close == -1:
            # Unbalanced brace — keep verbatim rather than corrupting
            out_parts.append(message[brace_open:])
            break

        inner = message[brace_open + 1 : brace_close]
        header_match = _ICU_HEADER_RE.match(inner)
        if not header_match:
            # Simple placeholder like {user} or {{name}} — preserve verbatim
            out_parts.append(message[brace_open : brace_close + 1])
            pos = brace_close + 1
            continue

        var_name, kind, body = header_match.group(1), header_match.group(2), header_match.group(3)
        offset_prefix, branches = _parse_branches(body)
        if not branches:
            out_parts.append(message[brace_open : brace_close + 1])
            pos = brace_close + 1
            continue

        translated_branches: Dict[str, str] = {}
        ordered_keys: List[str] = []
        for selector, branch_text in branches:
            translated_branch = translate_icu_message(branch_text, translate_fn, target_lang=target_lang)
            translated_branches[selector] = translated_branch
            ordered_keys.append(selector)

        # Ensure required CLDR target-language plural categories exist
        if kind == "plural":
            req_cats = get_plural_categories(target_lang)
            fallback_src = translated_branches.get("other") or translated_branches[ordered_keys[-1]]
            for cat in req_cats:
                if cat not in translated_branches:
                    translated_branches[cat] = fallback_src
                    ordered_keys.append(cat)

        branch_strs = [f"{sel} {{{translated_branches[sel]}}}" for sel in ordered_keys]
        prefix_str = f"{offset_prefix} " if offset_prefix else ""
        out_parts.append(f"{{{var_name}, {kind}, {prefix_str}{' '.join(branch_strs)}}}")
        pos = brace_close + 1

    return "".join(out_parts)
