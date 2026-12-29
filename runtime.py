# SPDX-License-Identifier: GPL-2.0-or-later
"""Bind each skin integration hook once and validate the Kodi script before install."""
from textwrap import indent


def include(dest, name, hooks):
    path = dest / name
    result = []
    remaining = dict(hooks)
    for line in path.read_text(encoding="utf-8").splitlines(True):
        if line.lstrip().startswith("# @"):
            prefix, slot = line.rstrip().split("# @")
            result.append(indent(remaining.pop(slot), prefix))
        else:
            result.append(line)
    if remaining:
        raise ValueError(f"{name} has no slots for {sorted(remaining)}")
    output = "".join(result)
    compile(output, name, "exec")
    path.write_text(output, encoding="utf-8")
