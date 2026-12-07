"""Deterministic, text-level editing of a Studio 5000 L5X export.

The L5X is edited as text (not re-serialised XML) so the diff stays limited to the
touched rungs/tags and CDATA/whitespace conventions are preserved. Derived exports
(logic/tags/datatypes/index) are regenerated afterwards with the scrub script, never
hand-edited.
"""

from __future__ import annotations

import re
from pathlib import Path


class Patch:
    def __init__(self, path: str | Path):
        self.path = Path(path)
        raw = self.path.read_bytes()
        self.bom = raw.startswith(b"\xef\xbb\xbf")
        self.text = raw.decode("utf-8-sig")
        self.crlf = "\r\n" in self.text
        self.nl = "\r\n" if self.crlf else "\n"
        if self.crlf:
            self.text = self.text.replace("\r\n", "\n")

    # ------------------------------------------------------------------ io
    def save(self) -> None:
        out = self.text.replace("\n", self.nl) if self.crlf else self.text
        data = out.encode("utf-8")
        if self.bom:
            data = b"\xef\xbb\xbf" + data
        self.path.write_bytes(data)

    # ------------------------------------------------------------ locating
    def _program_span(self, program: str) -> tuple[int, int]:
        start = self.text.index(f'<Program Name="{program}" ')
        end = self.text.index("</Program>", start) + len("</Program>")
        return start, end

    def _routine_span(self, program: str, routine: str) -> tuple[int, int]:
        ps, pe = self._program_span(program)
        tag = f'<Routine Name="{routine}" Type="RLL">'
        start = self.text.index(tag, ps)
        if start >= pe:
            raise KeyError(f"{program}/{routine}")
        end = self.text.index("</Routine>", start) + len("</Routine>")
        return start, end

    def _rung_span(self, program: str, routine: str, number: int) -> tuple[int, int]:
        rs, re_ = self._routine_span(program, routine)
        tag = f'<Rung Number="{number}" Type="N">'
        start = self.text.index(tag, rs)
        if start >= re_:
            raise KeyError(f"{program}/{routine} rung {number}")
        end = self.text.index("</Rung>", start) + len("</Rung>")
        return start, end

    def rung_count(self, program: str, routine: str) -> int:
        rs, re_ = self._routine_span(program, routine)
        return len(re.findall(r'<Rung Number="\d+" Type="N">', self.text[rs:re_]))

    def get_rung(self, program: str, routine: str, number: int) -> str:
        s, e = self._rung_span(program, routine, number)
        m = re.search(r"<Text>\n<!\[CDATA\[(.*?)\]\]>\n</Text>", self.text[s:e], re.S)
        return m.group(1)

    # ------------------------------------------------------------- editing
    @staticmethod
    def _rung_xml(number: int, text: str, comment: str | None) -> str:
        parts = [f'<Rung Number="{number}" Type="N">']
        if comment:
            parts.append(f"<Comment>\n<![CDATA[{comment}]]>\n</Comment>")
        parts.append(f"<Text>\n<![CDATA[{text}]]>\n</Text>")
        parts.append("</Rung>")
        return "\n".join(parts)

    def set_rung(self, program: str, routine: str, number: int, text: str, expect: str | None = None,
                 comment: str | None = None, keep_comment: bool = True) -> None:
        """Replace the neutral text of one rung. `expect` guards against editing the wrong rung."""
        s, e = self._rung_span(program, routine, number)
        block = self.text[s:e]
        old = re.search(r"<Text>\n<!\[CDATA\[(.*?)\]\]>\n</Text>", block, re.S).group(1)
        if expect is not None and old != expect:
            raise ValueError(f"{program}/{routine} r{number}: current text differs from expectation\n{old}")
        cm = re.search(r"<Comment>\n<!\[CDATA\[(.*?)\]\]>\n</Comment>", block, re.S)
        new_comment = comment if comment is not None else (cm.group(1) if (cm and keep_comment) else None)
        self.text = self.text[:s] + self._rung_xml(number, text, new_comment) + self.text[e:]

    def edit_rung(self, program: str, routine: str, number: int, old: str, new: str, count: int = 1) -> None:
        """Replace a substring inside one rung's neutral text; fails unless it matches exactly `count` times."""
        cur = self.get_rung(program, routine, number)
        if cur.count(old) != count:
            raise ValueError(f"{program}/{routine} r{number}: '{old}' found {cur.count(old)} times (want {count})\n{cur}")
        self.set_rung(program, routine, number, cur.replace(old, new))

    def append_rung(self, program: str, routine: str, text: str, comment: str | None = None) -> int:
        rs, re_ = self._routine_span(program, routine)
        number = self.rung_count(program, routine)
        close = self.text.index("</RLLContent>", rs)
        self.text = self.text[:close] + self._rung_xml(number, text, comment) + "\n" + self.text[close:]
        return number

    def insert_rung(self, program: str, routine: str, at: int, text: str, comment: str | None = None) -> None:
        """Insert a rung before rung `at`, renumbering the following rungs of that routine."""
        rs, re_ = self._routine_span(program, routine)
        block = self.text[rs:re_]
        if at > self.rung_count(program, routine):
            raise IndexError(at)
        block = re.sub(r'<Rung Number="(\d+)" Type="N">', lambda m: f'<Rung Number="{int(m.group(1)) + (1 if int(m.group(1)) >= at else 0)}" Type="N">', block)
        marker = f'<Rung Number="{at + 1}" Type="N">' if at < self.rung_count(program, routine) else "</RLLContent>"
        pos = block.index(marker)
        block = block[:pos] + self._rung_xml(at, text, comment) + "\n" + block[pos:]
        self.text = self.text[:rs] + block + self.text[re_:]

    def add_routine(self, program: str, name: str, rungs: list[tuple[str, str | None]]) -> None:
        ps, pe = self._program_span(program)
        close = self.text.index("</Routines>", ps)
        body = "\n".join(self._rung_xml(i, t, c) for i, (t, c) in enumerate(rungs))
        xml = f'<Routine Name="{name}" Type="RLL">\n<RLLContent>\n{body}\n</RLLContent>\n</Routine>\n'
        self.text = self.text[:close] + xml + self.text[close:]

    def add_controller_tags(self, xml: str) -> None:
        start = self.text.index("<Tags>")
        end = self.text.index("</Tags>", start)
        self.text = self.text[:end] + xml.rstrip("\n") + "\n" + self.text[end:]

    def add_datatype(self, xml: str) -> None:
        end = self.text.index("</DataTypes>")
        self.text = self.text[:end] + xml.rstrip("\n") + "\n" + self.text[end:]

    def tag_span(self, name: str, program: str | None = None) -> tuple[int, int]:
        lo, hi = (0, len(self.text))
        if program:
            ps, pe = self._program_span(program)
            lo = self.text.index("<Tags>", ps)
            hi = self.text.index("</Tags>", lo)
        else:
            lo = self.text.index("<Tags>")
            hi = self.text.index("</Tags>", lo)
        start = self.text.index(f'<Tag Name="{name}" ', lo)
        if start >= hi:
            raise KeyError(name)
        end = self.text.index("</Tag>", start) + len("</Tag>")
        return start, end

    # ------------------------------------------------------------ removal
    def _cut(self, start: int, end: int) -> None:
        if self.text[end:end + 1] == "\n":
            end += 1
        self.text = self.text[:start] + self.text[end:]

    def remove_routine(self, program: str, routine: str) -> None:
        self._cut(*self._routine_span(program, routine))

    def remove_datatype(self, name: str) -> None:
        start = self.text.index(f'<DataType Name="{name}" ')
        self._cut(start, self.text.index("</DataType>", start) + len("</DataType>"))

    def remove_controller_tag(self, name: str) -> None:
        self._cut(*self.tag_span(name))

    def remove_last_rung(self, program: str, routine: str, number: int) -> None:
        """Delete a trailing rung only (no renumbering of later rungs is ever needed)."""
        if number != self.rung_count(program, routine) - 1:
            raise ValueError(f"{program}/{routine} r{number} is not the last rung")
        self._cut(*self._rung_span(program, routine, number))

    def set_tag_description(self, name: str, desc: str) -> None:
        s, e = self.tag_span(name)
        block = self.text[s:e]
        new = re.sub(r"<Description>\s*<!\[CDATA\[.*?\]\]>\s*</Description>", f"<Description>\n<![CDATA[{desc}]]>\n</Description>", block, count=1, flags=re.S)
        if new == block:
            head_end = block.index(">") + 1
            new = block[:head_end] + f"\n<Description>\n<![CDATA[{desc}]]>\n</Description>" + block[head_end:]
        self.text = self.text[:s] + new + self.text[e:]

    def replace_once(self, old: str, new: str) -> None:
        if self.text.count(old) != 1:
            raise ValueError(f"expected exactly one match, found {self.text.count(old)}: {old[:80]}")
        self.text = self.text.replace(old, new)
