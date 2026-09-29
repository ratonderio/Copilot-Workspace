from __future__ import annotations

import csv
import re
from pathlib import Path

from ..diagnostics import Diagnostic, InputError, Location
from ..model import AOI, Datatype, Member, Parameter, Program, Project, Routine, Rung, Tag, Task
from ..sources import ExtractedFiles, discover


def load(source: str | Path) -> Project:
    files = discover(source)
    project = Project(name="", source_dir=str(files.logic.parent))
    _read_index(files, project)
    _read_logic(files, project)
    _read_datatypes(files, project)
    _read_tags(files, project)
    _validate(project, files)
    return project


def _lines(path: Path) -> list[str]:
    try:
        return path.read_text(encoding="utf-8-sig").splitlines()
    except (OSError, UnicodeError) as exc:
        raise InputError(f"Cannot read {path}: {exc}") from exc


def _read_index(files: ExtractedFiles, project: Project) -> None:
    lines = _lines(files.index)
    task_name: str | None = None
    kind = priority = rate = ""
    programs: list[str] = []

    def finish_task() -> None:
        if task_name is not None:
            project.tasks.append(Task(task_name, kind, priority, rate, tuple(programs)))

    for line_no, line in enumerate(lines, 1):
        match = re.fullmatch(r"Controller: \*\*(.*?)\*\*.*", line)
        if match:
            project.name = match.group(1)
            continue
        match = re.fullmatch(r"- \*\*(.*?)\*\* \((.*?), priority (.*?), rate (.*?)\)", line)
        if match:
            finish_task()
            task_name, kind, priority, rate = match.groups()
            programs = []
            continue
        match = re.fullmatch(r"  - (.+)", line)
        if match and task_name is not None:
            programs.append(match.group(1))
            continue
        match = re.fullmatch(r"\| (Program|AOI):([^|]+) \| ([^|]+) \| ([^|]+) \| (\d+) \|", line)
        if match:
            owner_kind, owner, routine_name, language, count = (v.strip() for v in match.groups())
            key = f"{owner_kind}:{owner}/{routine_name}"
            if key.casefold() in project.routines:
                raise InputError(f"Duplicate routine in {files.index}:{line_no}: {key}")
            project.routines[key.casefold()] = Routine(
                f"{owner_kind}:{owner}", routine_name, language,
                expected_count=int(count), location=Location(str(files.index), line_no, f"{owner_kind}:{owner}", routine_name)
            )
    finish_task()
    if not project.name or not project.tasks or not project.routines:
        raise InputError(f"Missing controller, task, or routine inventory in {files.index}")


def _read_logic(files: ExtractedFiles, project: Project) -> None:
    lines = _lines(files.logic)
    owner_kind = owner = ""
    routine: Routine | None = None
    comment_for: int | None = None
    comment_lines: list[str] = []
    seen_rungs: set[int] = set()

    for line_no, line in enumerate(lines, 1):
        match = re.fullmatch(r"## Program: (.*?)  \(main routine: (.*?)\)", line)
        if match:
            owner_kind, owner, main = "Program", *match.groups()
            project.programs[owner.casefold()] = Program(owner, main)
            routine = None
            continue
        match = re.fullmatch(r"## AOI: (.*?)  \(rev (.*?)\)", line)
        if match:
            owner_kind, owner, revision = "AOI", *match.groups()
            aoi = project.aois.setdefault(owner.casefold(), AOI(owner))
            aoi.revision = revision
            aoi.location = Location(str(files.logic), line_no, f"AOI:{owner}")
            routine = None
            continue
        match = re.fullmatch(r"### (.*?) / (.*?)  \((.*?)\)", line)
        if match:
            heading_owner, name, language = match.groups()
            if heading_owner != owner or not owner_kind:
                raise InputError(f"Unexpected routine owner at {files.logic}:{line_no}")
            key = f"{owner_kind}:{owner}/{name}".casefold()
            routine = project.routines.get(key)
            if routine is None:
                raise InputError(f"Routine absent from index at {files.logic}:{line_no}: {key}")
            if routine.language != language:
                raise InputError(f"Routine language mismatch at {files.logic}:{line_no}: {key}")
            routine.location = Location(str(files.logic), line_no, routine.container, routine.name)
            comment_for = None
            seen_rungs = set()
            continue
        match = re.fullmatch(r"; Rung (\d+) comment: ?(.*)", line)
        if match and routine is not None:
            comment_for = int(match.group(1))
            comment_lines = [match.group(2)]
            continue
        match = re.fullmatch(r"Rung (\d+): (.*)", line)
        if match:
            if routine is None:
                raise InputError(f"Rung outside routine at {files.logic}:{line_no}")
            number, text = int(match.group(1)), match.group(2)
            if number in seen_rungs:
                raise InputError(f"Duplicate rung {number} in {routine.key} at {files.logic}:{line_no}")
            seen_rungs.add(number)
            if not text.endswith(";"):
                raise InputError(f"Rung lacks semicolon at {files.logic}:{line_no}")
            comment = "\n".join(comment_lines).strip() if comment_for == number else ""
            routine.rungs.append(Rung(number, text, comment, Location(str(files.logic), line_no, routine.container, routine.name, number)))
            comment_for = None
            comment_lines = []
            continue
        if comment_for is not None and routine is not None and line and not line.startswith(("#", "---", ";")):
            comment_lines.append(line)


def _table_records(lines: list[str], start: int, columns: int) -> list[tuple[int, list[str]]]:
    records: list[tuple[int, list[str]]] = []
    for index in range(start, len(lines)):
        line = lines[index]
        if line.startswith("## ") or line.startswith("### "):
            break
        if line.startswith("|"):
            cells = [cell.strip() for cell in line[1:].removesuffix("|").split("|", columns - 1)]
            if len(cells) != columns or cells[0] in {"Member", "Parameter"} or all(re.fullmatch(r"-+", cell) for cell in cells):
                continue
            records.append((index + 1, cells))
        elif records and line and not line.startswith(("_", "#")):
            records[-1][1][-1] += "\n" + line.strip()
    return records


def _read_datatypes(files: ExtractedFiles, project: Project) -> None:
    lines = _lines(files.datatypes)
    section = ""
    for index, line in enumerate(lines):
        if line == "## User-defined types":
            section = "udt"
            continue
        if line == "## Add-On Instruction parameters":
            section = "aoi"
            continue
        match = re.fullmatch(r"### (.+)", line)
        if not match:
            continue
        name = match.group(1)
        location = Location(str(files.datatypes), index + 1)
        if section == "udt":
            datatype = Datatype(name, location=location)
            for row_line, cells in _table_records(lines, index + 1, 4):
                member, data_type, dimensions, description = cells
                datatype.members.append(Member(member, data_type, dimensions, description, Location(str(files.datatypes), row_line)))
            project.datatypes[name.casefold()] = datatype
        elif section == "aoi":
            aoi = project.aois.setdefault(name.casefold(), AOI(name))
            for row_line, cells in _table_records(lines, index + 1, 5):
                parameter, usage, data_type, required, description = cells
                if required not in {"true", "false"}:
                    raise InputError(f"Invalid AOI required value at {files.datatypes}:{row_line}")
                aoi.parameters.append(Parameter(parameter, usage, data_type, required == "true", description, Location(str(files.datatypes), row_line)))


def _read_tags(files: ExtractedFiles, project: Project) -> None:
    try:
        with files.tags.open(newline="", encoding="utf-8-sig") as stream:
            reader = csv.DictReader(stream)
            expected = {"name", "scope", "tag_type", "data_type", "dimensions", "alias_for", "description"}
            if set(reader.fieldnames or ()) != expected:
                raise InputError(f"Unexpected CSV columns in {files.tags}")
            previous_line = 1
            for row in reader:
                line_no = previous_line + 1
                previous_line = reader.line_num
                if None in row or not row["name"] or not row["scope"] or not row["data_type"]:
                    raise InputError(f"Malformed tag row in {files.tags}:{line_no}")
                tag = Tag(*(row[field] or "" for field in ("name", "scope", "tag_type", "data_type", "dimensions", "alias_for", "description")), Location(str(files.tags), line_no))
                key = f"{tag.scope}:{tag.name}".casefold()
                if key in project.tags:
                    raise InputError(f"Duplicate tag in {files.tags}:{line_no}: {tag.scope}:{tag.name}")
                project.tags[key] = tag
    except (OSError, UnicodeError, csv.Error) as exc:
        raise InputError(f"Cannot parse {files.tags}: {exc}") from exc


def _validate(project: Project, files: ExtractedFiles) -> None:
    for routine in project.routines.values():
        if routine.location is None or routine.location.file == str(files.index):
            project.diagnostics.append(Diagnostic("ROUTINE_MISSING", f"{routine.key} is absent from logic", "error", routine.location))
            continue
        actual = len(routine.rungs)
        if actual != routine.expected_count:
            project.diagnostics.append(Diagnostic("RUNG_COUNT_MISMATCH", f"{routine.key}: index lists {routine.expected_count} rungs; logic has {actual}", "error", routine.location))
        numbers = [r.number for r in routine.rungs]
        if numbers != list(range(actual)):
            project.diagnostics.append(Diagnostic("RUNG_NUMBER_GAP", f"{routine.key}: rung numbers are not consecutive from zero", "error", routine.location))
    for task in project.tasks:
        for program in task.programs:
            if program.casefold() not in project.programs:
                project.diagnostics.append(Diagnostic("PROGRAM_MISSING", f"Task {task.name} references absent program {program}", "error"))
    for program in project.programs.values():
        if f"program:{program.name}/{program.main_routine}".casefold() not in project.routines:
            project.diagnostics.append(Diagnostic("MAIN_ROUTINE_MISSING", f"Main routine missing for {program.name}", "error"))
    aliases = [tag for tag in project.tags.values() if tag.alias_for]
    if aliases:
        project.diagnostics.append(Diagnostic("ALIASES_UNSUPPORTED", f"Alias resolution is unsupported for {len(aliases)} tag(s)", "error", aliases[0].location))
