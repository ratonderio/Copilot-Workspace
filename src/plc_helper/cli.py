from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict

from .analysis import build_references, complete, query_references, resolve_query
from .backends import load_project
from .diagnostics import Diagnostic, InputError
from .model import Project, Routine


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="plc-helper", description="Inspect a Rockwell PLC project extract")
    commands = parser.add_subparsers(dest="command", required=True)
    for command in ("overview", "routine", "writers", "readers"):
        sub = commands.add_parser(command)
        sub.add_argument("project", help="Project root or extracted-source directory")
        if command == "routine":
            sub.add_argument("routine", help="Routine name or Owner/Routine")
        if command in {"writers", "readers"}:
            sub.add_argument("tag", help="Tag path, optionally qualified by scope")
        sub.add_argument("--format", choices=("text", "json"), default="text")
    return parser


def _diagnostics(project: Project, routine: Routine | None = None) -> list[Diagnostic]:
    if routine is None:
        return project.diagnostics
    return [d for d in project.diagnostics if d.location and d.location.container == routine.container and d.location.routine == routine.name]


def _overview(project: Project) -> dict:
    unresolved = sorted({reference.path.split(".", 1)[0].split("[", 1)[0] for reference in project.references if reference.scope == "unresolved"}, key=str.casefold)
    return {
        "command": "overview", "project": project.name, "backend": "extracted",
        "source_dir": project.source_dir, "complete": complete(project),
        "counts": {
            "tasks": len(project.tasks), "programs": len(project.programs),
            "routines": len(project.routines), "visible_rungs": sum(len(r.rungs) for r in project.routines.values()),
            "tags": len(project.tags), "datatypes": len(project.datatypes), "aois": len(project.aois),
            "references": len(project.references), "undeclared_roots": len(unresolved),
        },
        "tasks": [asdict(task) for task in project.tasks],
        "programs": [asdict(program) for program in project.programs.values()],
        "routines": [
            {"key": routine.key, "language": routine.language, "expected_rungs": routine.expected_count,
             "visible_rungs": len(routine.rungs)} for routine in project.routines.values()
        ],
        "datatypes": [datatype.name for datatype in project.datatypes.values()],
        "aois": [aoi.name for aoi in project.aois.values()],
        "undeclared_roots": unresolved,
        "diagnostics": [asdict(d) for d in project.diagnostics],
    }


def _routine(project: Project, name: str) -> dict:
    routine = project.routine(name)
    if routine is None:
        candidates = [r.key for r in project.routines.values() if r.name.casefold() == name.casefold()]
        if candidates:
            raise InputError(f"Ambiguous routine {name}; use one of: {', '.join(candidates)}")
        raise InputError(f"Routine not found: {name}")
    diagnostics = _diagnostics(project, routine)
    return {
        "command": "routine", "project": project.name, "routine": routine.key,
        "language": routine.language, "complete": not any(d.severity == "error" for d in diagnostics),
        "expected_rungs": routine.expected_count,
        "rungs": [asdict(rung) for rung in routine.rungs],
        "diagnostics": [asdict(d) for d in diagnostics],
    }


def _cross_references(project: Project, query: str, command: str) -> dict:
    role = "write" if command == "writers" else "read"
    scope, path = resolve_query(project, query)
    matches = query_references(project, query, role)
    return {
        "command": command, "project": project.name, "query": query,
        "resolved_scope": scope, "resolved_path": path, "complete": complete(project),
        "matches": [{"relation": match.relation, "reference": asdict(match.reference)} for match in matches],
        "diagnostics": [asdict(d) for d in project.diagnostics],
    }


def _print_text(result: dict) -> None:
    command = result["command"]
    if command == "overview":
        counts = result["counts"]
        print(f"{result['project']} ({result['backend']}) - {'complete' if result['complete'] else 'incomplete'}")
        print(", ".join(f"{value} {key.replace('_', ' ')}" for key, value in counts.items()))
        for task in result["tasks"]:
            print(f"Task {task['name']} ({task['kind']}, priority {task['priority']}): {', '.join(task['programs'])}")
        for program in result["programs"]:
            print(f"Program {program['name']}: main {program['main_routine']}")
    elif command == "routine":
        print(f"{result['routine']} ({result['language']}) - {'complete' if result['complete'] else 'incomplete'}")
        for rung in result["rungs"]:
            if rung["comment"]:
                print(f"; Rung {rung['number']} comment: {rung['comment']}")
            print(f"Rung {rung['number']}: {rung['text']}")
    else:
        status = "complete" if result["complete"] else "incomplete"
        print(f"{command} {result['resolved_scope']}:{result['resolved_path']} - {len(result['matches'])} matches ({status})")
        for match in result["matches"]:
            ref = match["reference"]
            loc = ref["location"]
            print(f"{loc['container']}/{loc['routine']} rung {loc['rung']} ({loc['file']}:{loc['line']}): "
                  f"{ref['instruction']} operand {ref['argument'] + 1} {ref['path']} "
                  f"[{match['relation']}, {ref['certainty']}{', range' if ref['extent'] == 'range' else ''}]")


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        project = load_project(args.project)
        build_references(project)
        if args.command in {"writers", "readers"}:
            result = _cross_references(project, args.tag, args.command)
        elif args.command == "routine":
            result = _routine(project, args.routine)
        else:
            result = _overview(project)
    except InputError as exc:
        print(f"plc-helper: {exc}", file=sys.stderr)
        return 2
    if args.format == "json":
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        _print_text(result)
        for diagnostic in result["diagnostics"]:
            print(f"{diagnostic['severity']}: {diagnostic['code']}: {diagnostic['message']}", file=sys.stderr)
    return 3 if not result["complete"] and args.command != "overview" else 0


if __name__ == "__main__":
    raise SystemExit(main())
