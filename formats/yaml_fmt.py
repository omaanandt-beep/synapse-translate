"""
formats/yaml_fmt.py
-------------------
Recursive YAML localization preserving keys, nesting, booleans, numbers, and nulls.
"""

import time
from typing import Any, Callable, Tuple

import yaml


def translate_yaml_content(
    raw_yaml: str,
    translate_fn: Callable[[str], str],
) -> Tuple[str, int, int]:
    """Translates YAML string values recursively while preserving all keys and types.

    Args:
        raw_yaml: UTF-8 YAML document content.
        translate_fn: Callable translating a single string value.

    Returns:
        Tuple of ``(translated_yaml_str, translated_value_count, elapsed_ms)``.
    """
    t0 = time.perf_counter()
    data = yaml.safe_load(raw_yaml)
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
    out = yaml.safe_dump(translated_data, allow_unicode=True, sort_keys=False)
    elapsed_ms = max(1, int((time.perf_counter() - t0) * 1000))
    return out, count, elapsed_ms
