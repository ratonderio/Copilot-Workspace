from __future__ import annotations

from dataclasses import dataclass

from .model import Branch, Instruction


class SyntaxError(ValueError):
    pass


@dataclass(frozen=True)
class OperandTag:
    path: str
    offset: int
    index_expression: bool = False


def _split_arguments(text: str) -> tuple[str, ...]:
    if not text.strip():
        return ()
    parts: list[str] = []
    start = 0
    depth = 0
    bracket = 0
    quote = ""
    index = 0
    while index < len(text):
        char = text[index]
        if quote:
            if char == quote:
                if index + 1 < len(text) and text[index + 1] == quote:
                    index += 1
                else:
                    quote = ""
        elif char in "'\"":
            quote = char
        elif char == "(":
            depth += 1
        elif char == ")":
            depth -= 1
        elif char == "[":
            bracket += 1
        elif char == "]":
            bracket -= 1
        elif char == "," and depth == 0 and bracket == 0:
            parts.append(text[start:index].strip())
            start = index + 1
        if depth < 0 or bracket < 0:
            raise SyntaxError("Unbalanced instruction argument")
        index += 1
    if quote or depth or bracket:
        raise SyntaxError("Unbalanced instruction argument")
    parts.append(text[start:].strip())
    return tuple(parts)


def parse_rung(text: str) -> tuple[Instruction | Branch, ...]:
    """Parse Rockwell function-style RLL text, including nested branches."""
    position = 0

    def sequence(end: str) -> tuple[Instruction | Branch, ...]:
        nonlocal position
        nodes: list[Instruction | Branch] = []
        while position < len(text):
            char = text[position]
            if char.isspace():
                position += 1
                continue
            if char in end:
                return tuple(nodes)
            if char == "[":
                start = position
                position += 1
                legs: list[tuple[Instruction | Branch, ...]] = []
                while True:
                    legs.append(sequence(",]"))
                    if position >= len(text):
                        raise SyntaxError("Unclosed branch")
                    delimiter = text[position]
                    position += 1
                    if delimiter == "]":
                        break
                nodes.append(Branch(tuple(legs), start))
                continue
            if not (char.isalpha() or char == "_"):
                raise SyntaxError(f"Unexpected {char!r} at offset {position}")
            start = position
            while position < len(text) and (text[position].isalnum() or text[position] == "_"):
                position += 1
            name = text[start:position]
            while position < len(text) and text[position].isspace():
                position += 1
            if position >= len(text) or text[position] != "(":
                raise SyntaxError(f"Expected '(' after {name} at offset {position}")
            position += 1
            arg_start = position
            depth = 1
            quote = ""
            while position < len(text) and depth:
                current = text[position]
                if quote:
                    if current == quote:
                        if position + 1 < len(text) and text[position + 1] == quote:
                            position += 1
                        else:
                            quote = ""
                elif current in "'\"":
                    quote = current
                elif current == "(":
                    depth += 1
                elif current == ")":
                    depth -= 1
                position += 1
            if depth or quote:
                raise SyntaxError(f"Unclosed call to {name}")
            nodes.append(Instruction(name, _split_arguments(text[arg_start:position - 1]), start, text[start:position]))
        return tuple(nodes)

    result = sequence(";")
    if position >= len(text) or text[position] != ";" or text[position + 1:].strip():
        raise SyntaxError("Rung must end with one semicolon")
    return result


def instructions(nodes: tuple[Instruction | Branch, ...]):
    for node in nodes:
        if isinstance(node, Instruction):
            yield node
        else:
            for leg in node.legs:
                yield from instructions(leg)


def operand_tags(text: str) -> list[OperandTag]:
    """Find tag paths in an operand; index expressions are separate reads."""
    found: list[OperandTag] = []
    position = 0
    while position < len(text):
        char = text[position]
        if char in "'\"":
            quote = char
            position += 1
            while position < len(text):
                if text[position] == quote:
                    position += 1
                    if position < len(text) and text[position] == quote:
                        position += 1
                        continue
                    break
                position += 1
            continue
        if char.isdigit() or (char == "." and position + 1 < len(text) and text[position + 1].isdigit()):
            position += 1
            while position < len(text) and (text[position].isdigit() or text[position] in ".eE+-"):
                position += 1
            if position < len(text) and text[position] == "#":
                position += 1
                while position < len(text) and (text[position].isalnum() or text[position] == "_"):
                    position += 1
            continue
        if not (char.isalpha() or char == "_"):
            position += 1
            continue
        start = position
        position += 1
        while position < len(text) and (text[position].isalnum() or text[position] in "_:"):
            position += 1
        index_reads: list[OperandTag] = []
        while position < len(text):
            if text[position] == "." and position + 1 < len(text) and (text[position + 1].isalnum() or text[position + 1] == "_"):
                position += 1
                while position < len(text) and (text[position].isalnum() or text[position] == "_"):
                    position += 1
            elif text[position] == "[":
                bracket_start = position
                depth = 1
                position += 1
                while position < len(text) and depth:
                    if text[position] == "[":
                        depth += 1
                    elif text[position] == "]":
                        depth -= 1
                    position += 1
                if depth:
                    raise SyntaxError("Unclosed array index")
                expression = text[bracket_start + 1:position - 1]
                for nested in operand_tags(expression):
                    index_reads.append(OperandTag(nested.path, bracket_start + 1 + nested.offset, True))
            else:
                break
        if position < len(text) and text[position] == "(":
            raise SyntaxError(f"Unsupported function expression at offset {start}")
        found.append(OperandTag(text[start:position], start))
        found.extend(index_reads)
    return found
