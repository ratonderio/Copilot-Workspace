from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Location:
    file: str
    line: int | None = None
    container: str | None = None
    routine: str | None = None
    rung: int | None = None
    column: int | None = None


@dataclass(frozen=True)
class Diagnostic:
    code: str
    message: str
    severity: str
    location: Location | None = None


class InputError(Exception):
    """The requested project or query cannot be interpreted reliably."""
