"""Known-false claim scanner: count statements that were later disproven.

Patterns are supplied by the caller (a project's own correction list), so the tool stays generic.
"""
from __future__ import annotations
import os, re

REFUTE_RE = re.compile(r"false|galat|wrong|retract|supersed|incorrect|circular|artifact|refut|withdrawn|myth", re.I)
SKIP_DIRS = {"__pycache__", ".git", "node_modules", "vendor", "third_party"}


def scan(roots, patterns, skip_dirs=None):
    """patterns: list of (regex, label). Returns (asserted, refuted, per_file)."""
    skip = set(skip_dirs or SKIP_DIRS)
    asserted, refuted = {}, {}
    per_file = {}
    for root in roots:
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = [d for d in dirnames if d not in skip]
            for name in filenames:
                if not name.lower().endswith((".md", ".txt", ".rst")):
                    continue
                path = os.path.join(dirpath, name)
                try:
                    with open(path, encoding="utf-8-sig", errors="replace") as f:
                        lines = f.read().splitlines()
                except OSError:
                    continue
                for i, line in enumerate(lines):
                    for pattern, label in patterns:
                        if not re.search(pattern, line, re.I):
                            continue
                        window = " ".join(lines[max(0, i - 1):i + 2])
                        if line.strip().startswith(">") or REFUTE_RE.search(window) or line.rstrip().endswith("?"):
                            refuted[label] = refuted.get(label, 0) + 1
                        else:
                            asserted[label] = asserted.get(label, 0) + 1
                            per_file[path] = per_file.get(path, 0) + 1
                        break
    return asserted, refuted, per_file
