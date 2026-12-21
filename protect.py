"""
protect.py
----------
Protects code blocks, inline code, URLs, emails, and template placeholders
so machine translation engines never alter or corrupt non-translatable tokens.
"""

import re
from typing import Dict, Tuple

# Patterns protected during code-safe / developer-safe translation
PROTECTED_TOKEN_RE = re.compile(
    r'(```[\s\S]*?```'              # Fenced code blocks
    r'|`[^`\n]+`'                   # Inline code
    r'|https?://[^\s\])>]+'         # URLs
    r'|[\w.+-]+@[\w-]+\.[\w.-]+'    # Emails
    r'|\{\{[^}]+\}\}'               # Double-brace template vars {{name}}
    r'|\{[a-zA-Z_][a-zA-Z0-9_]*\}'  # Single-brace placeholders {user_id}
    r'|%(?:\([^)]+\))?[sdif]'       # Printf-style placeholders %s, %d
    r')'
)


def protect_tokens(text: str) -> Tuple[str, Dict[str, str]]:
    """Replaces code blocks, inline code, URLs, emails, and template vars with safe placeholders.

    Returns:
        Tuple of ``(protected_text, token_map)`` where ``token_map`` maps each placeholder
        back to its original verbatim token.
    """
    token_map: Dict[str, str] = {}

    def _replace(match: re.Match) -> str:
        key = f"ZXQ{len(token_map)}XZ"
        token_map[key] = match.group(0)
        return key

    return PROTECTED_TOKEN_RE.sub(_replace, text), token_map


def restore_tokens(text: str, token_map: Dict[str, str]) -> str:
    """Restores protected tokens even if the translator adjusted casing or added spaces."""
    restored = text
    for key, original in token_map.items():
        if key in restored:
            restored = restored.replace(key, original)
        else:
            digits = key[3:-2]
            fuzzy = re.compile(rf'z\s*x\s*q\s*{re.escape(digits)}\s*x\s*z', re.IGNORECASE)
            restored = fuzzy.sub(lambda _: original, restored)
    return restored
