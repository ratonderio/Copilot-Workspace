from __future__ import annotations

from dataclasses import dataclass, field

from .diagnostics import Diagnostic, Location


@dataclass(frozen=True)
class Task:
    name: str
    kind: str
    priority: str
    rate: str
    programs: tuple[str, ...]


@dataclass(frozen=True)
class Program:
    name: str
    main_routine: str | None


@dataclass(frozen=True)
class Rung:
    number: int
    text: str
    comment: str
    location: Location


@dataclass
class Routine:
    container: str
    name: str
    language: str
    rungs: list[Rung] = field(default_factory=list)
    expected_count: int | None = None
    location: Location | None = None

    @property
    def key(self) -> str:
        return f"{self.container}/{self.name}"


@dataclass(frozen=True)
class Tag:
    name: str
    scope: str
    tag_type: str
    data_type: str
    dimensions: str
    alias_for: str
    description: str
    location: Location


@dataclass(frozen=True)
class Member:
    name: str
    data_type: str
    dimensions: str
    description: str
    location: Location


@dataclass
class Datatype:
    name: str
    members: list[Member] = field(default_factory=list)
    location: Location | None = None


@dataclass(frozen=True)
class Parameter:
    name: str
    usage: str
    data_type: str
    required: bool
    description: str
    location: Location


@dataclass
class AOI:
    name: str
    parameters: list[Parameter] = field(default_factory=list)
    revision: str | None = None
    location: Location | None = None


@dataclass(frozen=True)
class Instruction:
    name: str
    arguments: tuple[str, ...]
    offset: int
    text: str


@dataclass(frozen=True)
class Branch:
    legs: tuple[tuple[Instruction | Branch, ...], ...]
    offset: int


@dataclass(frozen=True)
class Reference:
    path: str
    scope: str
    role: str
    certainty: str
    instruction: str
    argument: int
    location: Location
    extent: str = "single"


@dataclass
class Project:
    name: str
    source_dir: str
    tasks: list[Task] = field(default_factory=list)
    programs: dict[str, Program] = field(default_factory=dict)
    routines: dict[str, Routine] = field(default_factory=dict)
    tags: dict[str, Tag] = field(default_factory=dict)
    datatypes: dict[str, Datatype] = field(default_factory=dict)
    aois: dict[str, AOI] = field(default_factory=dict)
    references: list[Reference] = field(default_factory=list)
    diagnostics: list[Diagnostic] = field(default_factory=list)

    def tag(self, scope: str, name: str) -> Tag | None:
        return self.tags.get(f"{scope.casefold()}:{name.casefold()}")

    def routine(self, name: str) -> Routine | None:
        matches = [r for r in self.routines.values() if r.key.casefold() == name.casefold()]
        if matches:
            return matches[0]
        matches = [r for r in self.routines.values() if r.key.split(":", 1)[-1].casefold() == name.casefold()]
        if len(matches) == 1:
            return matches[0]
        matches = [r for r in self.routines.values() if r.name.casefold() == name.casefold()]
        return matches[0] if len(matches) == 1 else None
