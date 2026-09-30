#!/usr/bin/env python3
"""
scrub_l5x.py — turn a verbose Studio 5000 L5X export into lean, agent-readable artifacts.

Why this exists: an L5X is mostly serialized tag *values* and module config blobs.
None of that helps anything reason about ladder logic, but it is the majority of the
bytes. Strip it and you keep the parts that actually carry meaning (rung neutral text,
tag shapes, UDT members, scan order) at a small fraction of the size.

Outputs (written next to each other in the output dir):
  <base>_logic.md      routines as neutral text, grouped by program, plus AOI routines
  <base>_tags.csv      name, scope, type, datatype, dimensions, alias target, description
  <base>_datatypes.md  UDT members and AOI parameter signatures
  <base>_index.md      controller summary, task scan order, routine inventory, size stats

Selective read mode (for agents that should not slurp the whole dump):
  --routine NAME       print just that routine's neutral text to stdout and exit
  --list               print the routine inventory to stdout and exit

Usage:
  python scrub_l5x.py Project.L5X -o scrubbed/
  python scrub_l5x.py Project.L5X --list
  python scrub_l5x.py Project.L5X --routine BLENDER_XFR
"""

import argparse
import csv
import os
import sys

try:
    from lxml import etree
    USING_LXML = True
except ImportError:  # stdlib fallback; fine for well-formed exports
    import xml.etree.ElementTree as etree
    USING_LXML = False


# --------------------------------------------------------------------------
# Parsing helpers
# --------------------------------------------------------------------------

def parse_l5x(path):
    """Parse the export and hand back the <Controller> element.

    lxml's recover mode matters here: real-world exports occasionally carry
    stray characters that make a strict parser bail on an otherwise usable file.
    """
    if USING_LXML:
        parser = etree.XMLParser(recover=True, huge_tree=True, strip_cdata=False)
        root = etree.parse(path, parser).getroot()
    else:
        root = etree.parse(path).getroot()

    strip_namespaces(root)

    controller = root.find("Controller")
    # Some partial exports (a single routine, a single program) put the content
    # under a different root, so fall back to the root itself rather than dying.
    return controller if controller is not None else root


def strip_namespaces(root):
    """L5X normally has no namespace, but partial exports sometimes do. Normalize."""
    for element in root.iter():
        if isinstance(element.tag, str) and "}" in element.tag:
            element.tag = element.tag.split("}", 1)[1]


def text_of(element):
    if element is None or element.text is None:
        return ""
    return element.text.strip()


def description_of(element):
    return text_of(element.find("Description"))


def children(parent, container_tag, item_tag):
    """Return item elements inside a container, tolerating a missing container."""
    if parent is None:
        return []
    container = parent.find(container_tag)
    if container is None:
        return []
    return container.findall(item_tag)


# --------------------------------------------------------------------------
# Routine extraction
# --------------------------------------------------------------------------

def extract_routine(routine_element):
    """Return (type, [(label, comment, code), ...]) for one routine.

    RLL rungs and ST lines flatten to text cleanly. FBD and SFC do not: their XML is
    mostly sheet coordinates and wire geometry, so we report them as present and
    unflattened rather than emitting noise that reads like logic but isn't.
    """
    routine_type = routine_element.get("Type", "Unknown")
    entries = []

    rll = routine_element.find("RLLContent")
    if rll is not None:
        for rung in rll.findall("Rung"):
            entries.append((
                f"Rung {rung.get('Number', '?')}",
                text_of(rung.find("Comment")),
                text_of(rung.find("Text")),
            ))
        return routine_type, entries

    st = routine_element.find("STContent")
    if st is not None:
        for line in st.findall("Line"):
            entries.append((f"Line {line.get('Number', '?')}", "", text_of(line)))
        return routine_type, entries

    return routine_type, entries


def render_routine(name, container_label, routine_element):
    routine_type, entries = extract_routine(routine_element)
    lines = [f"\n### {container_label} / {name}  ({routine_type})\n"]

    if not entries:
        lines.append(
            f"_{routine_type} routine: not flattened to text. Its logic lives in graphical "
            "form (sheet coordinates and wiring), which does not survive a text dump. "
            "Open it in Studio 5000 if this routine is in scope._\n"
        )
        return "\n".join(lines)

    for label, comment, code in entries:
        if comment:
            lines.append(f"; {label} comment: {comment}")
        lines.append(f"{label}: {code}" if code else f"{label}: (empty)")
    return "\n".join(lines)


def collect_routines(controller):
    """Inventory every routine as (container_label, routine_name, element)."""
    found = []

    for program in children(controller, "Programs", "Program"):
        program_name = program.get("Name", "UnnamedProgram")
        for routine in children(program, "Routines", "Routine"):
            found.append((f"Program:{program_name}", routine.get("Name", "?"), routine))

    for aoi in children(controller, "AddOnInstructionDefinitions", "AddOnInstructionDefinition"):
        aoi_name = aoi.get("Name", "UnnamedAOI")
        for routine in children(aoi, "Routines", "Routine"):
            found.append((f"AOI:{aoi_name}", routine.get("Name", "?"), routine))

    return found


# --------------------------------------------------------------------------
# Writers
# --------------------------------------------------------------------------

def write_logic(controller, path):
    parts = ["# Logic dump (neutral text)\n"]
    parts.append(
        "Rung text is Rockwell neutral text, exactly as it round-trips through the L5X. "
        "Comments are prefixed with `;`.\n"
    )

    program_elements = children(controller, "Programs", "Program")
    if program_elements:
        parts.append("\n---\n\n## Programs\n")
    for program in program_elements:
        program_name = program.get("Name", "UnnamedProgram")
        main_routine = program.get("MainRoutineName", "")
        header = f"\n## Program: {program_name}"
        if main_routine:
            header += f"  (main routine: {main_routine})"
        parts.append(header + "\n")
        program_description = description_of(program)
        if program_description:
            parts.append(f"_{program_description}_\n")
        for routine in children(program, "Routines", "Routine"):
            parts.append(render_routine(routine.get("Name", "?"), program_name, routine))

    aoi_elements = children(controller, "AddOnInstructionDefinitions", "AddOnInstructionDefinition")
    if aoi_elements:
        parts.append("\n---\n\n## Add-On Instructions\n")
        parts.append(
            "AOI logic is reused wherever the instruction is called, so a bug here "
            "propagates to every call site. Check the parameter signatures in the "
            "datatypes file alongside this logic.\n"
        )
    for aoi in aoi_elements:
        aoi_name = aoi.get("Name", "UnnamedAOI")
        parts.append(f"\n## AOI: {aoi_name}  (rev {aoi.get('Revision', '?')})\n")
        aoi_description = description_of(aoi)
        if aoi_description:
            parts.append(f"_{aoi_description}_\n")
        for routine in children(aoi, "Routines", "Routine"):
            parts.append(render_routine(routine.get("Name", "?"), aoi_name, routine))

    body = "\n".join(parts)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(body)
    return len(body)


def tag_rows_from(container, scope_label, rows):
    if container is None:
        return
    for tag in container.findall("Tag"):
        rows.append({
            "name": tag.get("Name", ""),
            "scope": scope_label,
            "tag_type": tag.get("TagType", ""),
            "data_type": tag.get("DataType", ""),
            "dimensions": tag.get("Dimensions", ""),
            "alias_for": tag.get("AliasFor", ""),
            "description": description_of(tag),
        })


def write_tags(controller, path):
    """Tag manifest with the <Data> value blobs deliberately dropped.

    An agent auditing logic needs a tag's name, shape, and intent. The serialized
    current/initial values are the single biggest chunk of most exports and tell it
    nothing about whether the logic is correct.
    """
    rows = []
    tag_rows_from(controller.find("Tags"), "controller", rows)

    for program in children(controller, "Programs", "Program"):
        program_name = program.get("Name", "UnnamedProgram")
        tag_rows_from(program.find("Tags"), f"program:{program_name}", rows)

    fields = ["name", "scope", "tag_type", "data_type", "dimensions", "alias_for", "description"]
    with open(path, "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    return len(rows)


def write_datatypes(controller, path):
    parts = ["# Data types and AOI signatures\n"]

    udts = children(controller, "DataTypes", "DataType")
    parts.append("\n## User-defined types\n")
    if not udts:
        parts.append("_None in this export._\n")
    for udt in udts:
        parts.append(f"\n### {udt.get('Name', '?')}")
        udt_description = description_of(udt)
        if udt_description:
            parts.append(f"_{udt_description}_")
        parts.append("\n| Member | Type | Dim | Description |")
        parts.append("|---|---|---|---|")
        for member in children(udt, "Members", "Member"):
            # Hidden members are the compiler's BOOL backing store, not design intent.
            if member.get("Hidden", "false").lower() == "true":
                continue
            parts.append(
                f"| {member.get('Name', '')} | {member.get('DataType', '')} "
                f"| {member.get('Dimension', '0')} | {description_of(member)} |"
            )

    aois = children(controller, "AddOnInstructionDefinitions", "AddOnInstructionDefinition")
    parts.append("\n\n## Add-On Instruction parameters\n")
    if not aois:
        parts.append("_None in this export._\n")
    for aoi in aois:
        parts.append(f"\n### {aoi.get('Name', '?')}")
        parts.append("\n| Parameter | Usage | Type | Required | Description |")
        parts.append("|---|---|---|---|---|")
        for parameter in children(aoi, "Parameters", "Parameter"):
            # EnableIn/EnableOut exist on every AOI and carry no design information.
            if parameter.get("Name", "") in ("EnableIn", "EnableOut"):
                continue
            parts.append(
                f"| {parameter.get('Name', '')} | {parameter.get('Usage', '')} "
                f"| {parameter.get('DataType', '')} | {parameter.get('Required', '')} "
                f"| {description_of(parameter)} |"
            )

    body = "\n".join(parts)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(body)
    return len(body)


def write_index(controller, routines, path, stats):
    parts = ["# Project index\n"]
    parts.append(f"\nController: **{controller.get('Name', '?')}** "
                 f"({controller.get('ProcessorType', 'unknown processor')})\n")

    parts.append("\n## Task scan order\n")
    parts.append(
        "Programs execute in the order listed within each task. Scan order is where "
        "a surprising number of 'impossible' bugs actually live, so check it before "
        "concluding a rung is wrong.\n"
    )
    tasks = children(controller, "Tasks", "Task")
    if not tasks:
        parts.append("\n_No tasks in this export._\n")
    for task in tasks:
        parts.append(
            f"\n- **{task.get('Name', '?')}** ({task.get('Type', '?')}, "
            f"priority {task.get('Priority', '-')}, rate {task.get('Rate', '-')})"
        )
        for scheduled in children(task, "ScheduledPrograms", "ScheduledProgram"):
            parts.append(f"  - {scheduled.get('Name', '?')}")

    parts.append("\n\n## Routine inventory\n")
    parts.append("\n| Container | Routine | Type | Rungs/Lines |")
    parts.append("|---|---|---|---|")
    for container_label, routine_name, element in routines:
        routine_type, entries = extract_routine(element)
        parts.append(f"| {container_label} | {routine_name} | {routine_type} | {len(entries)} |")

    parts.append("\n\n## Size\n")
    parts.append(f"\n- Raw L5X: {stats['raw_bytes']:,} bytes "
                 f"(~{stats['raw_tokens_low']:,}-{stats['raw_tokens_high']:,} tokens)")
    parts.append(f"- Scrubbed: {stats['scrubbed_bytes']:,} bytes "
                 f"(~{stats['scrubbed_tokens_low']:,}-{stats['scrubbed_tokens_high']:,} tokens)")
    parts.append(f"- Reduction: {stats['reduction']:.1f}x\n")

    body = "\n".join(parts)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(body)


# --------------------------------------------------------------------------
# Size reporting
# --------------------------------------------------------------------------

def token_range(character_count):
    """Heuristic only. Prose runs ~4 chars/token; XML punctuation tokenizes denser."""
    return character_count // 4, int(character_count / 3.2)


# --------------------------------------------------------------------------
# Entry point
# --------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("l5x_path", help="Path to the .L5X export")
    parser.add_argument("-o", "--output-dir", default="scrubbed", help="Output directory")
    parser.add_argument("--routine", help="Print one routine's neutral text to stdout and exit")
    parser.add_argument("--list", action="store_true", help="Print routine inventory and exit")
    args = parser.parse_args()

    if not os.path.isfile(args.l5x_path):
        sys.exit(f"File not found: {args.l5x_path}")

    controller = parse_l5x(args.l5x_path)
    routines = collect_routines(controller)

    if args.list:
        for container_label, routine_name, element in routines:
            routine_type, entries = extract_routine(element)
            print(f"{container_label:<32} {routine_name:<28} {routine_type:<6} {len(entries):>4}")
        return

    if args.routine:
        matches = [r for r in routines
                   if args.routine.lower() in r[1].lower()
                   or args.routine.lower() in r[0].lower()]
        if not matches:
            sys.exit(f"No routine matching '{args.routine}'. Try --list.")
        for container_label, routine_name, element in matches:
            print(render_routine(routine_name, container_label, element))
        return

    os.makedirs(args.output_dir, exist_ok=True)
    base = os.path.splitext(os.path.basename(args.l5x_path))[0]

    logic_path = os.path.join(args.output_dir, f"{base}_logic.md")
    tags_path = os.path.join(args.output_dir, f"{base}_tags.csv")
    types_path = os.path.join(args.output_dir, f"{base}_datatypes.md")
    index_path = os.path.join(args.output_dir, f"{base}_index.md")

    write_logic(controller, logic_path)
    tag_count = write_tags(controller, tags_path)
    write_datatypes(controller, types_path)

    raw_bytes = os.path.getsize(args.l5x_path)
    scrubbed_bytes = sum(os.path.getsize(p) for p in (logic_path, tags_path, types_path))
    raw_low, raw_high = token_range(raw_bytes)
    scrubbed_low, scrubbed_high = token_range(scrubbed_bytes)
    stats = {
        "raw_bytes": raw_bytes,
        "scrubbed_bytes": scrubbed_bytes,
        "raw_tokens_low": raw_low,
        "raw_tokens_high": raw_high,
        "scrubbed_tokens_low": scrubbed_low,
        "scrubbed_tokens_high": scrubbed_high,
        "reduction": raw_bytes / scrubbed_bytes if scrubbed_bytes else 0,
    }
    write_index(controller, routines, index_path, stats)

    print(f"Raw L5X:   {raw_bytes:>12,} bytes  (~{raw_low:,}-{raw_high:,} tokens)")
    print(f"Scrubbed:  {scrubbed_bytes:>12,} bytes  (~{scrubbed_low:,}-{scrubbed_high:,} tokens)")
    print(f"Reduction: {stats['reduction']:>12.1f}x")
    print(f"\nTags: {tag_count:,}   Routines: {len(routines):,}")
    print(f"\nWrote:\n  {index_path}\n  {logic_path}\n  {tags_path}\n  {types_path}")
    print(f"\n(lxml: {USING_LXML}. Token figures are heuristic; confirm with a real tokenizer.)")


if __name__ == "__main__":
    main()
