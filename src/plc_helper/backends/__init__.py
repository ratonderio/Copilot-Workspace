"""Input backends normalize source material into the common Project model."""

from pathlib import Path

from ..diagnostics import InputError
from ..model import Project
from .extracted import load as load_extracted


def load_project(source: str | Path) -> Project:
    """Dispatch by source format; future L5X loading enters here."""
    if Path(source).suffix.casefold() == ".l5x":
        raise InputError("L5X input is planned but unsupported in this milestone")
    return load_extracted(source)
