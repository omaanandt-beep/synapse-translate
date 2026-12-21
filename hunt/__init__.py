"""AST-based JSX/TSX hardcoded UI string hunter powered by tree-sitter."""

from hunt.scanner import (
    Finding,
    apply_hunt_findings,
    hunt_file,
    hunt_path,
)

__all__ = ["Finding", "hunt_file", "hunt_path", "apply_hunt_findings"]
