from __future__ import annotations

from dataclasses import dataclass

from .model import AOI, Instruction


@dataclass(frozen=True)
class Effect:
    argument: int
    role: str
    certainty: str = "definite"
    suffix: str = ""
    extent: str = "single"


# Roles describe data operands, not whether a rung is true at runtime.
# Keep signatures explicit; an unknown instruction is never guessed from its name.
_FIXED: dict[str, str] = {
    "XIC": "r", "XIO": "r", "OTE": "w", "OTL": "w", "OTU": "w",
    "ONS": "b", "AFI": "", "NOP": "",
    "EQ": "rr", "NE": "rr", "GT": "rr", "GE": "rr", "LT": "rr", "LE": "rr",
    "LIMIT": "rrr", "MEQ": "rrr",
    "MOVE": "rw", "CLR": "w", "CPT": "wr",
    "ADD": "rrw", "SUB": "rrw", "MUL": "rrw", "DIV": "rrw",
    "COP": "rwr", "CPS": "rwr", "FLL": "rwr",
    "GSV": "---w", "SSV": "---r", "SIZE": "---",
    "AVE": "r-wbr-", "RES": "w",
    "JSR": "--",
}


def effects(call: Instruction, aoi: AOI | None = None) -> list[Effect] | None:
    name = call.name.upper()
    if aoi is not None:
        required = [parameter for parameter in aoi.parameters if parameter.required]
        if len(call.arguments) == 1 + len(required):
            parameters = required
        elif len(call.arguments) == 1 + len(aoi.parameters):
            parameters = aoi.parameters
        else:
            return None
        result = [Effect(0, "read", "possible"), Effect(0, "write", "possible")]
        for index, parameter in enumerate(parameters, 1):
            usage = parameter.usage.casefold()
            if usage == "input":
                result.append(Effect(index, "read"))
            elif usage == "output":
                result.append(Effect(index, "write", "possible"))
            elif usage == "inout":
                result.extend((Effect(index, "read", "possible"), Effect(index, "write", "possible")))
            else:
                return None
        return result
    if name in {"TON", "TOF", "RTO"}:
        if len(call.arguments) != 3:
            return None
        result = [Effect(0, "read", suffix=".PRE")]
        for member in ("ACC", "DN"):
            result.extend((Effect(0, "read", suffix=f".{member}"), Effect(0, "write", suffix=f".{member}")))
        for member in ("EN", "TT"):
            result.append(Effect(0, "write", suffix=f".{member}"))
        result.extend((Effect(1, "read"), Effect(2, "read")))
        return result
    if name == "SIZE":
        if len(call.arguments) != 3:
            return None
        return [Effect(0, "inspect"), Effect(1, "read"), Effect(2, "write")]
    signature = _FIXED.get(name)
    if signature is None or len(signature) != len(call.arguments):
        return None
    result: list[Effect] = []
    for index, role in enumerate(signature):
        extent = "range" if name in {"COP", "CPS", "FLL"} and index in {0, 1} else "single"
        if role in {"r", "b"}:
            result.append(Effect(index, "read", extent=extent))
        if role in {"w", "b"}:
            result.append(Effect(index, "write", extent=extent))
    return result
