"""Access restrictions: every path a tool touches must resolve inside an allow-listed directory."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path


class ToolError(ValueError):
    """Raised for invalid input or forbidden access. Message is safe to show to the model."""


@dataclass(frozen=True)
class Sandbox:
    """Allow-list of readable and writable directories, relative to a project root."""

    root: Path
    readable: tuple[str, ...] = ("data", "evaluation", "projects", "outputs", "reports")
    writable: tuple[str, ...] = ("reports",)
    max_bytes: int = 50 * 1024 * 1024
    _resolved_root: Path = field(init=False, repr=False)

    def __post_init__(self) -> None:
        object.__setattr__(self, "_resolved_root", Path(self.root).resolve())

    @classmethod
    def from_env(cls) -> Sandbox:
        """Root from $AIML_MCP_ROOT, else the repository root (two levels up)."""
        default = Path(__file__).resolve().parents[2]
        return cls(root=Path(os.environ.get("AIML_MCP_ROOT", default)))

    def _check(self, rel_path: str, allowed: tuple[str, ...], suffixes: set[str]) -> Path:
        if not rel_path or "\x00" in rel_path:
            raise ToolError("Path must be a non-empty string.")
        if Path(rel_path).is_absolute():
            raise ToolError("Use a path relative to the project root, not an absolute path.")
        resolved = (self._resolved_root / rel_path).resolve()  # also resolves symlinks
        for base in allowed:
            base_path = (self._resolved_root / base).resolve()
            if resolved == base_path or base_path in resolved.parents:
                break
        else:
            raise ToolError(
                f"Access denied: '{rel_path}' is outside the allowed folders {allowed}."
            )
        if suffixes and resolved.suffix.lower() not in suffixes:
            raise ToolError(
                f"Unsupported file type '{resolved.suffix}'. Allowed: {sorted(suffixes)}."
            )
        return resolved

    def readable_file(self, rel_path: str, suffixes: set[str]) -> Path:
        path = self._check(rel_path, self.readable, suffixes)
        if not path.is_file():
            raise ToolError(f"File not found: '{rel_path}'.")
        if path.stat().st_size > self.max_bytes:
            raise ToolError(f"File too large (> {self.max_bytes // 1_000_000} MB).")
        return path

    def readable_dir(self, rel_path: str) -> Path:
        if rel_path in ("", "."):
            return self._resolved_root
        path = self._check(rel_path, self.readable, set())
        if not path.is_dir():
            raise ToolError(f"Directory not found: '{rel_path}'.")
        return path

    def writable_file(self, rel_path: str, suffixes: set[str]) -> Path:
        path = self._check(rel_path, self.writable, suffixes)
        path.parent.mkdir(parents=True, exist_ok=True)
        return path

    def relative(self, path: Path) -> str:
        return path.resolve().relative_to(self._resolved_root).as_posix()
