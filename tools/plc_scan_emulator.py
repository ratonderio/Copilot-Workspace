"""Offline scan emulator for the Adjuvants ladder (engineering aid, NOT a controller or Studio test).

Interprets the repository's neutral-text rungs with Logix rung semantics: sequential evaluation, branches that OR their
legs, output instructions executed only on a true rung, OTE following the rung, TON/TOF with a fixed virtual scan time.
Field I/O is whatever the ladder's own SIM layer produces, so a test drives the machine the way an HMI would: write
operator/engineering tags between scans and observe. The AOIs used by this project are alarm/HOA HMI helpers and are
treated as no-ops. Results show what the *ladder text* does; they do not replace Studio verify, bench or field tests.
"""

from __future__ import annotations

import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from plc_helper.model import Branch  # noqa: E402
from plc_helper.neutral_text import parse_rung, operand_tags  # noqa: E402
from plc_helper.backends.extracted import load  # noqa: E402

PROJECT = ROOT / "Projects/Adjuvants (1100102682)"
TASK_ORDER = ("MainProgram", "Devices", "Mapping")  # MainTask program order from the index
NOOP = {"NOP", "SPG_ALM_RST", "SPG_HOA_RST", "SPG_ROC", "SPG_SCP", "STATE_MACHINE_TRACE", "GSV", "SSV", "SIZE", "AVE", "FLL"}
TAG_TOKEN = re.compile(r"(?<![\w.:\]])[A-Za-z_][\w:]*(?:\.\w+|\[[^\]]*\])*")
NUMBER = re.compile(r"^[+-]?(\d+\.?\d*|\.\d+)([eE][+-]?\d+)?$")


def _num(text: str):
    text = text.strip()
    if NUMBER.match(text):
        return float(text) if re.search(r"[.eE]", text) else int(text)
    if "#" in text:
        base, digits = text.split("#", 1)
        if base.isdigit():
            try:
                return int(digits.replace("_", ""), int(base))
            except ValueError:
                return None
    return None


class Emu:
    def __init__(self, dt_ms: int = 50, project_dir: Path = PROJECT):
        self.dt = dt_ms
        self.v: dict[str, float | int] = {}
        self.scans = 0
        self.project = load(project_dir)
        self.rungs: dict[tuple[str, str], list] = {}
        for routine in self.project.routines.values():
            if routine.language != "RLL" or routine.container.startswith("AOI:"):
                continue
            program = routine.container.removeprefix("Program:")
            self.rungs[(program.lower(), routine.name.lower())] = [(r.number, parse_rung(r.text)) for r in routine.rungs]
        self._load_initial_values(project_dir / "current/Adjuvants_current.L5X")
        self.v["s:fs"] = 1
        self.program = "MainProgram"
        self._pcache: dict[str, str] = {}

    # ---------------------------------------------------------------- data
    def _load_initial_values(self, path: Path) -> None:
        root = ET.parse(path).getroot()

        def value(text: str | None):
            return None if text is None else _num(text)

        def put(key: str, raw: str | None):
            number = value(raw)
            if number is not None and number != 0:
                self.v[key.lower()] = number

        def walk_members(prefix: str, node) -> None:
            for child in node:
                tag = child.tag
                if tag == "DataValueMember":
                    put(f"{prefix}.{child.get('Name')}", child.get("Value"))
                elif tag == "StructureMember":
                    walk_members(f"{prefix}.{child.get('Name')}", child)
                elif tag == "ArrayMember":
                    walk_array(f"{prefix}.{child.get('Name')}", child)

        def walk_array(prefix: str, node) -> None:
            elements = node.findall("Element")
            if len(elements) > 300:
                return
            for element in elements:
                index = element.get("Index")
                target = f"{prefix}{index}"
                if element.get("Value") is not None:
                    put(target, element.get("Value"))
                for sub in element:
                    if sub.tag == "Structure":
                        walk_members(target, sub)
                    elif sub.tag == "DataValue":
                        put(target, sub.get("Value"))

        for tag in root.iter("Tag"):
            name = tag.get("Name")
            data = next((d for d in tag.findall("Data") if d.get("Format") == "Decorated"), None)
            if data is None:
                continue
            for node in data:
                if node.tag == "DataValue":
                    put(name, node.get("Value"))
                elif node.tag == "Structure":
                    walk_members(name, node)
                elif node.tag == "Array":
                    walk_array(name, node)

    # ------------------------------------------------------------- tag access
    def path(self, operand: str) -> str:
        cached = self._pcache.get(operand)
        if cached is not None:
            return cached
        text = operand.strip()
        if "[" in text:
            resolved = ''
            pos = 0
            while pos < len(text):
                if text[pos] != '[':
                    resolved += text[pos]
                    pos += 1
                    continue
                start = pos + 1
                depth = 1
                pos += 1
                while pos < len(text) and depth:
                    depth += (text[pos] == '[') - (text[pos] == ']')
                    pos += 1
                if depth:
                    raise ValueError(f'Unclosed array index: {operand}')
                resolved += f'[{int(self.expr(text[start:pos-1]))}]'
            return resolved.replace(" ", "").lower()
        result = text.replace(" ", "").lower()
        self._pcache[operand] = result
        return result

    def get(self, operand: str):
        key = self.path(operand)
        if key in self.v:
            return self.v[key]
        tail = key.rsplit(".", 1)
        if len(tail) == 2 and tail[1].isdigit():
            return (int(self.get(tail[0])) >> int(tail[1])) & 1
        return 0

    def put(self, operand: str, val) -> None:
        key = self.path(operand)
        tail = key.rsplit(".", 1)
        if len(tail) == 2 and tail[1].isdigit() and key not in self.v:
            parent = int(self.get(tail[0]))
            bit = 1 << int(tail[1])
            self.v[tail[0]] = (parent | bit) if val else (parent & ~bit)
            return
        self.v[key] = val

    def val(self, operand: str):
        number = _num(operand)
        if number is not None:
            return number
        return self.get(operand)

    def expr(self, text: str):
        number = _num(text)
        if number is not None:
            return number
        if re.fullmatch(r'[A-Za-z_][\w:]*', text):
            return self.get(text)
        code = text
        for token in reversed([t for t in operand_tags(text) if not t.index_expression]):
            code = code[:token.offset] + f'_g({token.path!r})' + code[token.offset+len(token.path):]
        return eval(code, {"_g": self.get})  # noqa: S307 - arithmetic over repository-controlled ladder text

    # --------------------------------------------------------------- execution
    def run_seq(self, nodes, state: bool) -> bool:
        for node in nodes:
            if isinstance(node, Branch):
                out = False
                for leg in node.legs:
                    out = self.run_seq(leg, state) or out
                state = out
            else:
                state = self.exec(node, state)
        return state

    def exec(self, node, state: bool) -> bool:
        name, a = node.name, node.arguments
        if name == "XIC":
            return state and bool(self.get(a[0]))
        if name == "XIO":
            return state and not self.get(a[0])
        if name in ("EQ", "NE", "GT", "GE", "LT", "LE"):
            x, y = self.val(a[0]), self.val(a[1])
            ok = {"EQ": x == y, "NE": x != y, "GT": x > y, "GE": x >= y, "LT": x < y, "LE": x <= y}[name]
            return state and ok
        if name == "LIMIT":
            lo, t, hi = self.val(a[0]), self.val(a[1]), self.val(a[2])
            return state and ((lo <= t <= hi) if lo <= hi else (t >= lo or t <= hi))
        if name == "ONS":
            stored = bool(self.get(a[0]))
            self.put(a[0], 1 if state else 0)
            return state and not stored
        if name == "OTE":
            self.put(a[0], 1 if state else 0)
            return state
        if name == "OTL":
            if state:
                self.put(a[0], 1)
            return state
        if name == "OTU":
            if state:
                self.put(a[0], 0)
            return state
        if name in ("TON", "TOF"):
            self.timer(name, a[0], state)
            return state
        if name == "JSR":
            if state:
                self.call(a[0])
            return state
        if name == "RES":
            if state:
                base = self.path(a[0])
                for member in ("acc", "dn", "en", "tt"):
                    self.v[f"{base}.{member}"] = 0
            return state
        if name in NOOP:
            return state
        if not state:
            return state
        if name == "MOVE":
            self.put(a[1], self.val(a[0]))
        elif name == "CLR":
            self.put(a[0], 0)
        elif name in ("ADD", "SUB", "MUL", "DIV"):
            x, y = self.val(a[0]), self.val(a[1])
            r = {"ADD": x + y, "SUB": x - y, "MUL": x * y, "DIV": (x / y if y else 0)}[name]
            self.put(a[2], self.store_value(a[2], r))
        elif name == "CPT":
            self.put(a[0], self.store_value(a[0], self.expr(a[1])))
        elif name in ("CPS", "COP"):
            src, dst = self.path(a[0]), self.path(a[1])
            moved = False
            for key in [k for k in self.v if k.startswith(src + ".")]:
                self.v[dst + key[len(src):]] = self.v[key]
                moved = True
            if not moved and src in self.v:
                self.v[dst] = self.v[src]
        else:
            raise NotImplementedError(f"{name} in {node.text}")
        return state

    def store_value(self, dest: str, r):
        key = self.path(dest)
        if key.endswith((".pre", ".acc")):
            return int(round(r))
        return r

    def timer(self, kind: str, operand: str, state: bool) -> None:
        base = self.path(operand)
        pre = self.v.get(f"{base}.pre", 0)
        acc = self.v.get(f"{base}.acc", 0)
        dn = self.v.get(f"{base}.dn", 0)
        if kind == "TON":
            if state:
                if not dn:
                    acc = min(acc + self.dt, max(pre, acc))
                dn = 1 if acc >= pre else 0
                en, tt = 1, 0 if dn else 1
            else:
                acc, dn, en, tt = 0, 0, 0, 0
        else:
            if state:
                acc, dn, en, tt = 0, 1, 1, 0
            else:
                en = 0
                if dn:
                    acc += self.dt
                    if acc >= pre:
                        dn, tt = 0, 0
                    else:
                        tt = 1
                else:
                    tt = 0
        self.v[f"{base}.acc"], self.v[f"{base}.dn"], self.v[f"{base}.en"], self.v[f"{base}.tt"] = acc, dn, en, tt

    def call(self, routine: str) -> None:
        saved = self.program
        rungs = self.rungs.get((self.program.lower(), routine.lower()))
        if rungs is None:
            raise KeyError(f"{self.program}/{routine}")
        for _, nodes in rungs:
            self.run_seq(nodes, True)
        self.program = saved

    def scan(self, count: int = 1) -> None:
        for _ in range(count):
            for program in TASK_ORDER:
                self.program = program
                main = {"MainProgram": "MainRoutine", "Devices": "Mainroutine", "Mapping": "MainRoutine"}[program]
                self.call(main)
            self.v["s:fs"] = 0
            self.scans += 1

    # ------------------------------------------------------------ test helpers
    def run(self, seconds: float, until=None) -> bool:
        """Scan for up to `seconds` of virtual time; stop early when `until(self)` is true. Returns whether it was met."""
        for _ in range(int(seconds * 1000 / self.dt)):
            self.scan()
            if until is not None and until(self):
                return True
        return until is None or bool(until(self))

    def set(self, operand: str, val=1) -> None:
        self.put(operand, val)

    def press(self, operand: str) -> None:
        """Momentary HMI push: set, scan once (the ladder consumes/clears it)."""
        self.put(operand, 1)
        self.scan()

    def g(self, operand: str):
        return self.get(operand)


if __name__ == "__main__":
    emu = Emu()
    emu.scan(3)
    print("scans:", emu.scans, "BLENDER states:", emu.g("BLENDER_XFR.STATES"), "SPG states:", emu.g("SPG_BLP_XFR.STATES"))
