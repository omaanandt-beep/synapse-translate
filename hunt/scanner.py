"""
hunt/scanner.py
---------------
Real AST scanner for ``.jsx``, ``.tsx``, ``.js``, and ``.ts`` React components using
``tree-sitter`` + ``tree-sitter-javascript`` + ``tree-sitter-typescript``.

Extracts likely hardcoded user-facing UI strings from:
- ``jsx_text`` nodes inside JSX elements
- Allowlisted user-facing JSX attribute string literals (``placeholder``, ``title``,
  ``alt``, ``aria-label``, ``label``, ``helperText``, ``tooltip``, etc.)

With ``--apply``, rewrites files to ``{t("generated.key")}`` and writes/merges keys
into the target ``en.json`` locale file.
"""

import json
import os
import re
from dataclasses import asdict, dataclass
from typing import Any, Dict, List, Optional, Set, Tuple

import tree_sitter_javascript as tsjs
import tree_sitter_typescript as tsts
from tree_sitter import Language, Node, Parser

_JS_LANG = Language(tsjs.language())
_TSX_LANG = Language(tsts.language_tsx())
_TS_LANG = Language(tsts.language_typescript())

_JSX_ATTR_ALLOWLIST: Set[str] = {
    "placeholder",
    "title",
    "alt",
    "aria-label",
    "label",
    "helperText",
    "description",
    "tooltip",
    "caption",
    "emptyText",
    "errorMessage",
    "loadingText",
}

_SKIP_DIRS: Set[str] = {
    "node_modules",
    ".git",
    "dist",
    "build",
    ".next",
    "coverage",
    "__tests__",
    "__mocks__",
    "storybook-static",
    "out",
}

_SKIP_FILE_RE = re.compile(r'\.(?:test|spec|stories|story|d)\.[jt]sx?$', re.IGNORECASE)
_ENTITY_ONLY_RE = re.compile(r'^(?:&[a-zA-Z0-9#]+;|\s)+$')
_HAS_ALPHA_RE = re.compile(r'[A-Za-z]{2,}')
_URL_RE = re.compile(r'^https?://', re.IGNORECASE)
_CODE_LIKE_RE = re.compile(r'^[\w./:-]+$')
_IGNORED_WORDS: Set[str] = {
    "px", "em", "rem", "vh", "vw", "auto", "none", "true", "false", "null", "undefined",
    "utf-8", "json", "xml", "svg", "png", "jpg", "jpeg", "webp", "pdf", "csv",
    "get", "post", "put", "delete", "patch", "head", "options", "ok", "id", "url",
}


@dataclass(frozen=True)
class Finding:
    """One hardcoded UI string discovered by the AST scanner."""

    file: str
    line: int
    col: int
    start_byte: int
    end_byte: int
    kind: str  # "jsx_text" | "jsx_attr"
    attr_name: Optional[str]
    text: str
    suggested_key: str

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def _slugify(value: str, max_len: int = 32) -> str:
    slug = re.sub(r'[^a-z0-9]+', '_', value.lower()).strip('_')
    if not slug:
        slug = "text"
    return slug[:max_len].strip('_')


def _make_key(file_path: str, text: str, used_keys: Set[str]) -> str:
    stem = os.path.splitext(os.path.basename(file_path))[0]
    ns = _slugify(stem, max_len=20)
    tail = _slugify(text, max_len=28)
    base = f"{ns}.{tail}"
    key = base
    counter = 2
    while key in used_keys:
        key = f"{base}_{counter}"
        counter += 1
    used_keys.add(key)
    return key


def _is_likely_ui_text(raw: str, *, is_attr: bool = False) -> bool:
    """Filters out whitespace, symbols, entities, URLs, and code-like identifiers."""
    text = re.sub(r'\s+', ' ', raw).strip()
    if len(text) < 2:
        return False
    if text.lower() in _IGNORED_WORDS:
        return False
    if _ENTITY_ONLY_RE.match(text):
        return False
    if _URL_RE.match(text):
        return False
    if not _HAS_ALPHA_RE.search(text):
        return False
    # Single camelCase / snake_case / path-like tokens in JSX attrs are often IDs, not prose
    if is_attr and " " not in text and _CODE_LIKE_RE.match(text):
        if "_" in text or "/" in text or "-" in text or "." in text or text.islower() and len(text) < 4:
            return False
    # Ignore pure CSS / template fragments inside jsx_text
    if any(ch in text for ch in ("=>", "&&", "||", "==", "!=")):
        return False
    # Ignore single lowercase JSX token fragments
    if not is_attr and " " not in text and len(text) <= 2:
        return False
    return True


def _get_parser_for_file(path: str) -> Optional[Parser]:
    ext = os.path.splitext(path)[1].lower()
    if ext == ".tsx":
        return Parser(_TSX_LANG)
    if ext in (".jsx", ".js"):
        return Parser(_JS_LANG)
    if ext == ".ts":
        return Parser(_TS_LANG)
    return None


def _strip_quotes(raw_bytes: bytes) -> str:
    txt = raw_bytes.decode("utf-8", errors="replace")
    if len(txt) >= 2 and txt[0] in ('"', "'") and txt[-1] == txt[0]:
        return txt[1:-1]
    return txt


def hunt_file(path: str, used_keys: Optional[Set[str]] = None) -> List[Finding]:
    """Scans a single ``.jsx``/``.tsx``/``.js``/``.ts`` file using tree-sitter AST."""
    parser = _get_parser_for_file(path)
    if parser is None or not os.path.isfile(path):
        return []

    with open(path, "rb") as f:
        source_bytes = f.read()

    tree = parser.parse(source_bytes)
    keys = used_keys if used_keys is not None else set()
    findings: List[Finding] = []

    def _walk(node: Node) -> None:
        if node.type == "jsx_text":
            # Skip text directly inside <style> or <script> tags
            parent = node.parent
            if parent is not None and parent.type == "jsx_element":
                opening = parent.child_by_field_name("open_tag")
                if opening is not None:
                    tag_name = opening.child_by_field_name("name")
                    if tag_name is not None and tag_name.text.decode("utf-8", errors="ignore").lower() in ("style", "script", "code", "pre"):
                        return
            raw_text = node.text.decode("utf-8", errors="replace")
            cleaned = re.sub(r'\s+', ' ', raw_text).strip()
            if _is_likely_ui_text(cleaned, is_attr=False):
                findings.append(
                    Finding(
                        file=path,
                        line=node.start_point[0] + 1,
                        col=node.start_point[1] + 1,
                        start_byte=node.start_byte,
                        end_byte=node.end_byte,
                        kind="jsx_text",
                        attr_name=None,
                        text=cleaned,
                        suggested_key=_make_key(path, cleaned, keys),
                    )
                )
            return

        if node.type == "jsx_attribute":
            children = node.children
            if len(children) >= 3:
                attr_node = children[0]
                attr_name = attr_node.text.decode("utf-8", errors="ignore")
                if attr_name in _JSX_ATTR_ALLOWLIST:
                    val_node = children[-1]
                    if val_node.type == "string":
                        unquoted = _strip_quotes(val_node.text)
                        if _is_likely_ui_text(unquoted, is_attr=True):
                            findings.append(
                                Finding(
                                    file=path,
                                    line=val_node.start_point[0] + 1,
                                    col=val_node.start_point[1] + 1,
                                    start_byte=val_node.start_byte,
                                    end_byte=val_node.end_byte,
                                    kind="jsx_attr",
                                    attr_name=attr_name,
                                    text=unquoted.strip(),
                                    suggested_key=_make_key(path, unquoted, keys),
                                )
                            )
            return

        for child in node.children:
            _walk(child)

    _walk(tree.root_node)
    return findings


def hunt_path(target_path: str, *, include_js_ts: bool = False) -> List[Finding]:
    """Recursively scans a file or directory for hardcoded JSX/TSX UI strings."""
    if os.path.isfile(target_path):
        return hunt_file(target_path)

    exts = {".jsx", ".tsx"}
    if include_js_ts:
        exts.update({".js", ".ts"})

    used_keys: Set[str] = set()
    all_findings: List[Finding] = []

    for root, dirs, files in os.walk(target_path):
        dirs[:] = sorted(d for d in dirs if d not in _SKIP_DIRS)
        for fname in sorted(files):
            if _SKIP_FILE_RE.search(fname):
                continue
            ext = os.path.splitext(fname)[1].lower()
            if ext not in exts:
                continue
            full_path = os.path.join(root, fname)
            all_findings.extend(hunt_file(full_path, used_keys=used_keys))

    return all_findings


def apply_hunt_findings(
    findings: List[Finding],
    locale_out: str,
    *,
    t_func: str = "t",
) -> Tuple[int, int]:
    """Rewrites source files to use ``{t("key")}`` and merges extracted strings into ``locale_out``."""
    by_file: Dict[str, List[Finding]] = {}
    for f in findings:
        by_file.setdefault(f.file, []).append(f)

    # Load existing en.json if present
    locale_data: Dict[str, Any] = {}
    if os.path.exists(locale_out):
        with open(locale_out, "r", encoding="utf-8") as fp:
            loaded = json.load(fp)
            if isinstance(loaded, dict):
                locale_data = loaded

    files_modified = 0
    for fpath, file_findings in by_file.items():
        with open(fpath, "rb") as fp:
            buf = bytearray(fp.read())
        # Replace from end to start so byte offsets remain valid
        for item in sorted(file_findings, key=lambda x: x.start_byte, reverse=True):
            replacement = f'{{{t_func}("{item.suggested_key}")}}'.encode("utf-8")
            buf[item.start_byte : item.end_byte] = replacement
            locale_data[item.suggested_key] = item.text
        with open(fpath, "wb") as fp:
            fp.write(buf)
        files_modified += 1

    os.makedirs(os.path.dirname(locale_out) or ".", exist_ok=True)
    with open(locale_out, "w", encoding="utf-8") as fp:
        json.dump(locale_data, fp, ensure_ascii=False, indent=2)

    return files_modified, len(findings)
