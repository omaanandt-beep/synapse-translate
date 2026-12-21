"""
glossary/lock.py
----------------
Parses glossary lock rules (`source = target` or `source => target`) and replaces
matching source terms with protected placeholders mapped to locked target terms.
"""

import re
from typing import Dict, Tuple


def parse_glossary_text(raw_glossary: str) -> Dict[str, str]:
    """Parses `source = target` (or `source => target`) lines into a glossary dictionary."""
    glossary: Dict[str, str] = {}
    for line in raw_glossary.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        sep = "=>" if "=>" in stripped else ("=" if "=" in stripped else None)
        if not sep:
            continue
        src_term, tgt_term = stripped.split(sep, 1)
        src_term = src_term.strip()
        tgt_term = tgt_term.strip()
        if src_term and tgt_term:
            glossary[src_term] = tgt_term
    return glossary


def apply_glossary_locks(
    text: str,
    glossary: Dict[str, str],
    start_index: int = 0,
) -> Tuple[str, Dict[str, str]]:
    """Replaces glossary source terms with protected placeholders mapped to locked target terms."""
    if not glossary:
        return text, {}
    sorted_terms = sorted(glossary.keys(), key=len, reverse=True)
    pattern = re.compile(r'(' + '|'.join(re.escape(t) for t in sorted_terms) + r')', re.IGNORECASE)
    canonical_lower = {k.lower(): v for k, v in glossary.items()}
    token_map: Dict[str, str] = {}
    idx = start_index

    def _replace(match: re.Match) -> str:
        nonlocal idx
        matched = match.group(0)
        locked_target = canonical_lower.get(matched.lower(), matched)
        key = f"ZXQ{idx}XZ"
        idx += 1
        token_map[key] = locked_target
        return key

    return pattern.sub(_replace, text), token_map
