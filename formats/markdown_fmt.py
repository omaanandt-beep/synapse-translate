"""
formats/markdown_fmt.py
-----------------------
Markdown and plain-text localization preserving fenced code blocks, headings, and lists.
"""

import re
import time
from typing import Callable, List, Tuple

_HEADING_RE = re.compile(r'^(\s{0,3}#{1,6}\s+)(.*)$')
_LIST_RE = re.compile(r'^(\s*(?:[-*+]|\d+\.)\s+)(.*)$')


def translate_markdown_content(
    raw_md: str,
    translate_fn: Callable[[str], str],
) -> Tuple[str, int, int]:
    """Translates Markdown/plain-text documents preserving fenced code blocks and structure.

    Args:
        raw_md: UTF-8 Markdown or plain text content.
        translate_fn: Callable translating a single text line/segment.

    Returns:
        Tuple of ``(translated_md_str, translated_block_count, elapsed_ms)``.
    """
    t0 = time.perf_counter()
    lines = raw_md.splitlines()
    out_lines: List[str] = []
    in_fence = False
    translated_blocks = 0

    for line in lines:
        stripped = line.strip()
        if stripped.startswith("```") or stripped.startswith("~~~"):
            in_fence = not in_fence
            out_lines.append(line)
            continue
        if in_fence or not stripped:
            out_lines.append(line)
            continue

        m_head = _HEADING_RE.match(line)
        if m_head and m_head.group(2).strip():
            tr = translate_fn(m_head.group(2))
            translated_blocks += 1
            out_lines.append(f"{m_head.group(1)}{tr}")
            continue

        m_list = _LIST_RE.match(line)
        if m_list and m_list.group(2).strip():
            tr = translate_fn(m_list.group(2))
            translated_blocks += 1
            out_lines.append(f"{m_list.group(1)}{tr}")
            continue

        tr = translate_fn(line)
        translated_blocks += 1
        out_lines.append(tr)

    elapsed_ms = max(1, int((time.perf_counter() - t0) * 1000))
    return "\n".join(out_lines), translated_blocks, elapsed_ms
