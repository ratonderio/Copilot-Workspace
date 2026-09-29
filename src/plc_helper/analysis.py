from __future__ import annotations

import re
from dataclasses import dataclass

from .diagnostics import Diagnostic, InputError, Location
from .model import Project, Reference, Routine
from .neutral_text import SyntaxError as RungSyntaxError
from .neutral_text import instructions, operand_tags, parse_rung
from .semantics import effects


@dataclass(frozen=True)
class Match:
    reference: Reference
    relation: str


def _root(path: str) -> str:
    return re.split(r"[.\[]", path, maxsplit=1)[0]


def _scope(project: Project, routine: Routine, path: str) -> str:
    root = _root(path)
    if routine.container.startswith("AOI:"):
        return routine.container.casefold()
    program = routine.container.removeprefix("Program:")
    if project.tag(f"program:{program}", root):
        return f"program:{program}".casefold()
    if project.tag("controller", root):
        return "controller"
    return "unresolved"


def build_references(project: Project) -> None:
    project.references.clear()
    project.diagnostics = [d for d in project.diagnostics if d.code not in {"RUNG_SYNTAX", "UNSUPPORTED_INSTRUCTION", "OPERAND_SYNTAX", "UNDECLARED_TAG_ROOTS", "JSR_PARAMETERS_UNSUPPORTED"}]
    for routine in project.routines.values():
        if routine.language != "RLL":
            project.diagnostics.append(Diagnostic("UNSUPPORTED_LANGUAGE", f"{routine.key}: {routine.language} is unsupported", "error", routine.location))
            continue
        for rung in routine.rungs:
            try:
                calls = instructions(parse_rung(rung.text))
                for call in calls:
                    column = len(f"Rung {rung.number}: ") + call.offset + 1
                    location = Location(rung.location.file, rung.location.line, routine.container, routine.name, rung.number, column)
                    aoi = project.aois.get(call.name.casefold())
                    call_effects = effects(call, aoi)
                    if call_effects is None:
                        project.diagnostics.append(Diagnostic("UNSUPPORTED_INSTRUCTION", f"{call.name} has an unknown or mismatched signature ({len(call.arguments)} operands)", "error", location))
                        continue
                    seen: set[tuple[str, str, str, str, int, str]] = set()
                    for effect in call_effects:
                        operand = call.arguments[effect.argument]
                        for tag in operand_tags(operand):
                            role = "read" if tag.index_expression else effect.role
                            if role == "inspect":
                                continue
                            path = tag.path + ("" if tag.index_expression else effect.suffix)
                            scope = _scope(project, routine, path)
                            key = (path.casefold(), scope, role, effect.certainty, effect.argument, effect.extent)
                            if key not in seen:
                                seen.add(key)
                                project.references.append(Reference(path, scope, role, effect.certainty, call.name, effect.argument, location, effect.extent))
                    if call.name.upper() == "JSR" and len(call.arguments) > 1 and any(operand_tags(argument) for argument in call.arguments[1:]):
                        project.diagnostics.append(Diagnostic("JSR_PARAMETERS_UNSUPPORTED", "JSR data parameters require a validated signature", "error", location))
            except RungSyntaxError as exc:
                project.diagnostics.append(Diagnostic("RUNG_SYNTAX", str(exc), "error", rung.location))
    unresolved = sorted({_root(ref.path) for ref in project.references if ref.scope == "unresolved"}, key=str.casefold)
    if unresolved:
        project.diagnostics.append(Diagnostic("UNDECLARED_TAG_ROOTS", f"{len(unresolved)} referenced roots have no declaration in the tags CSV: {', '.join(unresolved)}", "warning"))


def resolve_query(project: Project, query: str) -> tuple[str, str]:
    if query.casefold().startswith("program:") or query.casefold().startswith("aoi:"):
        parts = query.split(":", 2)
        if len(parts) != 3 or not parts[1] or not parts[2]:
            raise InputError(f"Invalid scoped tag query: {query}")
        scope, path = f"{parts[0]}:{parts[1]}".casefold(), parts[2]
    elif query.casefold().startswith("controller:"):
        scope, path = "controller", query.split(":", 1)[1]
    else:
        path = query
        root = _root(path)
        scopes = {tag.scope.casefold() for tag in project.tags.values() if tag.name.casefold() == root.casefold()}
        if len(scopes) > 1:
            raise InputError(f"Ambiguous tag {root}; qualify its scope")
        scope = next(iter(scopes)) if scopes else "unresolved"
    try:
        tokens = operand_tags(path)
    except RungSyntaxError as exc:
        raise InputError(f"Invalid tag path: {query}: {exc}") from exc
    if not tokens or tokens[0].path != path:
        raise InputError(f"Invalid tag path: {query}")
    root = _root(path)
    if scope.startswith("program:") and scope.split(":", 1)[1] not in project.programs:
        raise InputError(f"Program scope not found: {scope}")
    if scope.startswith("aoi:") and scope.split(":", 1)[1] not in project.aois:
        raise InputError(f"AOI scope not found: {scope}")
    declared = project.tag(scope, root) is not None
    referenced = any(ref.scope == scope and _root(ref.path).casefold() == root.casefold() for ref in project.references)
    if not declared and not referenced:
        raise InputError(f"Tag root is neither declared nor referenced in {scope}: {root}")
    definition = project.tag(scope, root)
    if definition is not None:
        data_type = definition.data_type
        for segment in _segments(path)[1:]:
            if segment.startswith("["):
                continue
            datatype = project.datatypes.get(data_type.casefold())
            if datatype is None:
                break
            member = next((item for item in datatype.members if item.name.casefold() == segment), None)
            if member is None:
                raise InputError(f"Member {segment} is not defined in {datatype.name} for {query}")
            data_type = member.data_type
    return scope, path


def _segments(path: str) -> list[str]:
    pieces: list[str] = []
    start = 0
    position = 0
    while position < len(path):
        char = path[position]
        if char == ".":
            if position > start:
                pieces.append(path[start:position].casefold())
            start = position + 1
        elif char == "[":
            if position > start:
                pieces.append(path[start:position].casefold())
            close = path.find("]", position + 1)
            if close < 0:
                raise InputError(f"Unclosed array index in tag path: {path}")
            pieces.append("[" + "".join(path[position + 1:close].split()).casefold() + "]")
            position = close
            start = close + 1
            if start < len(path) and path[start] == ".":
                start += 1
                position += 1
        position += 1
    if start < len(path):
        pieces.append(path[start:].casefold())
    return pieces


def _relation(query: str, reference: Reference) -> str | None:
    target = _segments(query)
    actual = _segments(reference.path)
    possible = False
    for left, right in zip(target, actual):
        if left == right:
            continue
        if left.startswith("[") and right.startswith("["):
            if reference.extent == "range" or not (re.fullmatch(r"\[\d+(?:,\d+)*\]", left) and re.fullmatch(r"\[\d+(?:,\d+)*\]", right)):
                possible = True
                continue
        return None
    if possible:
        return "possible_index_overlap"
    if len(target) == len(actual):
        return "exact"
    return "reference_is_parent" if len(actual) < len(target) else "reference_is_child"


def query_references(project: Project, query: str, role: str) -> list[Match]:
    scope, path = resolve_query(project, query)
    if not path or not _root(path):
        raise InputError(f"Invalid tag query: {query}")
    matches: list[Match] = []
    for reference in project.references:
        if reference.scope != scope or reference.role != role:
            continue
        relation = _relation(path, reference)
        if relation is not None:
            matches.append(Match(reference, relation))
    return matches


def complete(project: Project) -> bool:
    return not any(d.severity == "error" for d in project.diagnostics)
