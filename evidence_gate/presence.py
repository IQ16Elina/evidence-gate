"""L1 - presence: an anchor line, a state file with sections, paths that exist."""
from __future__ import annotations
import os, re

ANCHOR_RE = re.compile(r"^\s*GOAL-ANCHOR:\s*\S", re.M)
SECTIONS = ("GOAL", "ACTIVE", "DONE", "SUPERSEDED")
TAIL_RE = re.compile(r"([A-Za-z0-9_.\/-]+\.(?:c|h|exe|py|md|bin|json|txt|log|html|gif|png|csv|whl|gz|zip))\s*$")


def check_anchor(text: str):
    return [] if ANCHOR_RE.search(text) else ["missing GOAL-ANCHOR line"]


def check_anchor_file(path: str):
    with open(path, encoding="utf-8-sig", errors="replace") as f:
        return check_anchor(f.read())


def check_state(path: str):
    with open(path, encoding="utf-8-sig", errors="replace") as f:
        text = f.read()
    problems = [f"missing section: {s}" for s in SECTIONS
                if not re.search(r"^##\s+" + s + r"\b", text, re.M)]
    section = None
    for i, line in enumerate(text.splitlines(), 1):
        m = re.match(r"^##\s+(\w+)", line)
        if m:
            section = m.group(1)
            continue
        if section == "DONE" and line.startswith("- "):
            tail = TAIL_RE.search(line)
            if not tail:
                problems.append(f"line {i}: DONE item without artifact path")
            else:
                candidate = tail.group(1)
                if not (os.path.exists(candidate) or
                        os.path.exists(os.path.join(os.path.dirname(path), candidate))):
                    problems.append(f"line {i}: missing file {candidate}")
    return problems
