"""L2 - relevance: no ritual citations, and claims must point at work from this round."""
from __future__ import annotations
import collections, os, re
from .core import paths_in

CLAIM_RE = re.compile(r"VERIFY|PASS|verified|FOUND|\d\s*(?:hops|keys|M/s|%|BTC)", re.I)
RITUAL_SHARE = 0.60
RITUAL_MIN_FILES = 3
RITUAL_MIN_HITS = 2


def check_dir(path: str, ledger=None):
    files = sorted(f for f in os.listdir(path) if f.endswith(".md"))
    if not files:
        return ["no .md replies found"]
    texts, cited = {}, collections.Counter()
    for f in files:
        with open(os.path.join(path, f), encoding="utf-8-sig", errors="replace") as fh:
            t = fh.read()
        texts[f] = t
        cited.update(set(paths_in(t)))
    n = len(files)
    ritual = {k for k, v in cited.items()
              if n >= RITUAL_MIN_FILES and v >= RITUAL_MIN_HITS and v / n > RITUAL_SHARE}
    def resolve(x):
        return x if os.path.exists(x) else os.path.join(path, x)

    problems, prev = [], None
    for f in files:
        p = os.path.join(path, f)
        mtime = os.path.getmtime(p)
        text = texts[f]
        cited_here = paths_in(text)
        if not cited_here:
            if CLAIM_RE.search(text):
                problems.append(f"{f}: claim without any citation")
            prev = mtime
            continue
        if CLAIM_RE.search(text) and not [x for x in cited_here if x not in ritual]:
            problems.append(f"{f}: only ritual citations ({', '.join(sorted(set(cited_here))[:3])})")
        elif CLAIM_RE.search(text) and prev is not None:
            fresh = [x for x in cited_here
                     if os.path.exists(resolve(x)) and os.path.getmtime(resolve(x)) >= prev - 1]
            if not fresh:
                problems.append(f"{f}: no artifact produced or updated this round")
        prev = mtime
    return problems
