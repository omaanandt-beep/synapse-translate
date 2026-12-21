"""
formats/srt_fmt.py
------------------
SRT subtitle localization preserving cue indices and exact timestamps.
"""

import re
import time
from typing import Callable, List, Tuple

_TIMESTAMP_RE = re.compile(r'^\d{2}:\d{2}:\d{2},\d{3}\s*-->\s*\d{2}:\d{2}:\d{2},\d{3}')


def translate_srt_content(
    raw_srt: str,
    translate_fn: Callable[[str], str],
) -> Tuple[str, int, int]:
    """Translates SRT subtitle dialogue lines while preserving cue indices and timestamps.

    Args:
        raw_srt: UTF-8 SRT subtitle content.
        translate_fn: Callable translating a cue's dialogue text.

    Returns:
        Tuple of ``(translated_srt_str, cue_count, elapsed_ms)``.
    """
    t0 = time.perf_counter()
    blocks = re.split(r'\r?\n\s*\r?\n', raw_srt.strip())
    out_blocks: List[str] = []
    cue_count = 0

    for block in blocks:
        lines = block.splitlines()
        if not lines:
            continue
        header_lines: List[str] = []
        text_lines: List[str] = []
        seen_ts = False
        for line in lines:
            if not seen_ts and (line.strip().isdigit() or _TIMESTAMP_RE.match(line.strip())):
                header_lines.append(line)
                if _TIMESTAMP_RE.match(line.strip()):
                    seen_ts = True
            elif seen_ts:
                text_lines.append(line)
            else:
                text_lines.append(line)

        if text_lines:
            dialogue = "\n".join(text_lines)
            translated = translate_fn(dialogue)
            cue_count += 1
            out_blocks.append("\n".join(header_lines + [translated]))
        else:
            out_blocks.append("\n".join(header_lines))

    elapsed_ms = max(1, int((time.perf_counter() - t0) * 1000))
    return "\n\n".join(out_blocks) + "\n", cue_count, elapsed_ms
