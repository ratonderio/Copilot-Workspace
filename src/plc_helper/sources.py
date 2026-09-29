from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .diagnostics import InputError


@dataclass(frozen=True)
class ExtractedFiles:
    logic: Path
    index: Path
    datatypes: Path
    tags: Path


def discover(source: str | Path) -> ExtractedFiles:
    path = Path(source).resolve()
    if not path.is_dir():
        if path.suffix.casefold() == ".l5x":
            raise InputError("L5X input is planned but unsupported in this milestone")
        raise InputError(f"Project directory does not exist: {path}")
    directory = path / "current" if (path / "current").is_dir() else path
    candidates = list(directory.glob("*_logic.md"))
    sets: list[ExtractedFiles] = []
    for logic in candidates:
        stem = logic.name.removesuffix("_logic.md")
        files = ExtractedFiles(
            logic, directory / f"{stem}_index.md",
            directory / f"{stem}_datatypes.md", directory / f"{stem}_tags.csv"
        )
        if all(p.is_file() for p in (files.logic, files.index, files.datatypes, files.tags)):
            sets.append(files)
    if len(sets) != 1:
        raise InputError(
            f"Expected exactly one complete *_logic.md, *_index.md, "
            f"*_datatypes.md, *_tags.csv set in {directory}; found {len(sets)}"
        )
    return sets[0]
