from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class ProjectPaths:
    """Centralized access to important project paths."""

    root: Path

    @staticmethod
    def from_file(file: str | Path) -> "ProjectPaths":
        """Create paths relative to the repo root.

        We assume the entry point (main.py) lives directly under the repo root.
        """
        p = Path(file).resolve()
        root = p.parent
        return ProjectPaths(root=root)

    @property
    def datasets_dir(self) -> Path:
        return self.root / "datasets"

    @property
    def persistence_dir(self) -> Path:
        return self.root / "src" / "shared" / "persistence"

    @property
    def sqlite_db_path(self) -> Path:
        return self.root / "data" / "chargehub.db"
