"""
formats/json_fmt.py
-------------------
Recursive JSON i18n localization preserving all keys, nesting, and non-string types.
"""

import json
import time
from typing import Any, Callable, Tuple


def translate_json_content(
    raw_json: str,
    translate_fn: Callable[[str], str],
) -> Tuple[str, int, int]:
    """Translates JSON string values recursively while preserving all keys and structure.

    Args:
        raw_json: UTF-8 JSON document string.
        translate_fn: Callable translating a single string value.

    Returns:
        Tuple of ``(translated_json_str, translated_value_count, elapsed_ms)``.
    """
    t0 = time.perf_counter()
    data = json.loads(raw_json)
    count = 0

    def _walk(node: Any) -> Any:
        nonlocal count
        if isinstance(node, dict):
            return {k: _walk(v) for k, v in node.items()}
        if isinstance(node, list):
            return [_walk(item) for item in node]
        if isinstance(node, str) and node.strip():
            count += 1
            return translate_fn(node)
        return node

    translated_data = _walk(data)
    elapsed_ms = max(1, int((time.perf_counter() - t0) * 1000))
    return json.dumps(translated_data, ensure_ascii=False, indent=2), count, elapsed_ms
