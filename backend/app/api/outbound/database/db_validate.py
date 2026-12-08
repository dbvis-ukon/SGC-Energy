from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from app.local_logging import PRINT_ERR, PRINT_RESET, PRINT_BOLD, PRINT_SUCC


class RoundTripError(AssertionError):
    """Data read back from the DB differs from what was written."""


def diff(a: Any, b: Any, path: str = "$") -> list[str]:
    """Return the differences between a (sent) and b (received) with their path."""
    out: list[str] = []
    _diff(a, b, path, out)
    return out


def assert_same(sent: Any, received: Any, label: str) -> None:
    problems = diff(sent, received, label)
    if problems:
        print(f"{PRINT_ERR}{len(problems)} difference(s):\n  " + "\n  ".join(problems[:50]) + f"{PRINT_RESET}")
        exit(1)
    print(f"{PRINT_BOLD}{PRINT_SUCC}[Round trip] OK: {len(sent)} {label} identical{PRINT_RESET}")


def _diff(a: Any, b: Any, path: str, out: list[str]) -> None:
    if type(a) is not type(b):
        # strict: catches float->int, but exempts tuple -> list as JSON doesn't have tuples, and we coerce through anyway
        if type(a) is not tuple and type(b) is not list:
            out.append(f"{path}: type {type(a).__name__} -> {type(b).__name__}; example: ({a!r} -> {b!r})")
    elif isinstance(a, Mapping):
        out += [f"{path}.{k}: missing after round trip" for k in a.keys() - b.keys()]
        out += [f"{path}.{k}: unexpected key after round trip" for k in b.keys() - a.keys()]
        for k in a.keys() & b.keys():
            _diff(a[k], b[k], f"{path}.{k}", out)
    elif isinstance(a, list):
        if len(a) != len(b):
            out.append(f"{path}: length {len(a)} -> {len(b)}")
        for i, (x, y) in enumerate(zip(a, b)):
            _diff(x, y, f"{path}[{i}]", out)
    elif a != b:
        out.append(f"{path}: {a!r} -> {b!r}")
