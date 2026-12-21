"""
qa/linter.py
------------
Automated localization QA checks for placeholder survival, glossary adherence,
UI length expansion/contraction, and degenerate repetition-loop detection.
"""

import re
from typing import Any, Dict, List, Optional

from protect import PROTECTED_TOKEN_RE


def looks_corrupted(text: str) -> bool:
    """Detects degenerate CTranslate2/Argos repetition loops (e.g. 'mainstremainstremains...@@')."""
    if not text or not text.strip():
        return True
    if "@@" in text:
        return True
    if re.search(r'(.{3,18})\1{5,}', text):
        return True
    return False


def run_qa_checks(
    source_text: str,
    target_text: str,
    glossary: Optional[Dict[str, str]] = None,
) -> Dict[str, Any]:
    """Runs automated localization QA checks (placeholders, URLs, code, glossary, UI length)."""
    issues: List[str] = []
    score = 100

    if not target_text or not target_text.strip():
        return {"score": 0, "status": "FAIL", "issues": ["Translation output is empty."], "expansion_pct": 0}

    # 1. Verify every protected token (code/vars/URLs/emails) survived in target
    src_tokens = PROTECTED_TOKEN_RE.findall(source_text)
    missing_tokens = [tok for tok in src_tokens if tok not in target_text]
    if missing_tokens:
        score -= min(40, 20 * len(missing_tokens))
        issues.append(f"Missing/altered protected token(s): {', '.join(missing_tokens[:3])}")

    # 2. Verify glossary locks appear in target when source term was present in translatable prose
    #    (skip terms that only appeared inside protected URLs/code blocks)
    if glossary:
        prose_lower = PROTECTED_TOKEN_RE.sub(" ", source_text).lower()
        for src_term, tgt_term in glossary.items():
            if src_term.lower() in prose_lower and tgt_term not in target_text:
                score -= 15
                issues.append(f"Glossary lock missed: '{src_term}' -> '{tgt_term}'")

    # 3. UI Length Expansion check (critical for mobile/button localization)
    src_len = max(1, len(source_text.strip()))
    tgt_len = len(target_text.strip())
    expansion_pct = round(((tgt_len - src_len) / src_len) * 100)
    if expansion_pct > 55:
        score -= 10
        issues.append(f"Length expansion +{expansion_pct}% — may overflow compact UI buttons.")
    elif expansion_pct < -55 and src_len > 20:
        score -= 10
        issues.append(f"Length contraction {expansion_pct}% — verify no text was dropped.")

    score = max(0, score)
    if score >= 95 and not issues:
        status = "PASS"
    elif score >= 70:
        status = "WARN"
    else:
        status = "FAIL"

    return {
        "score": score,
        "status": status,
        "issues": issues,
        "expansion_pct": expansion_pct,
    }
