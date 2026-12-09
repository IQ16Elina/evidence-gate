"""CLI: evidence-gate check|claim|scan."""
from __future__ import annotations
import json, sys
from . import __version__
from .core import DEFAULT_LEDGER, load_ledger, paths_in
from .presence import check_anchor_file, check_state
from .relevance import check_dir
from . import ledger as L
from .falseclaims import scan as scan_claims

USAGE = """evidence-gate - mechanical evidence checks for agent output

  evidence-gate check anchor <file>              # L1: GOAL-ANCHOR line present
  evidence-gate check state <file>               # L1: sections + DONE paths exist
  evidence-gate check dir <dir> [--ledger L]     # L1+L2 (+L3 if ledger given)
  evidence-gate claim add "text" ARTIFACT [--cmd C] [--out F] [--mutable] [--ledger L]
  evidence-gate claim verify [--ledger L]
  evidence-gate claim supersede ID [--reason R] [--ledger L]
  evidence-gate scan <path...> --patterns P.json [--json]
  evidence-gate --version

Exit codes: 0 = pass, 1 = problems found, 2 = usage error.
"""


def _flag(argv, name, default=None):
    if name in argv:
        i = argv.index(name)
        if i + 1 < len(argv):
            return argv[i + 1]
    return default


def _strip_flags(argv):
    out, skip = [], False
    for i, a in enumerate(argv):
        if skip:
            skip = False
            continue
        if a in ("--ledger", "--cmd", "--out", "--reason", "--patterns"):
            skip = True
            continue
        out.append(a)
    return out


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] in ("-h", "--help", "help"):
        print(USAGE)
        return 0 if argv else 2
    if argv[0] == "--version":
        print("evidence-gate " + __version__)
        return 0

    mode = argv[0]
    if mode == "check":
        if len(argv) < 3:
            print(USAGE); return 2
        what, target = argv[1], argv[2]
        ledger_path = _flag(argv, "--ledger")
        if what == "anchor":
            problems = check_anchor_file(target)
        elif what == "state":
            problems = check_state(target)
        elif what == "dir":
            problems = check_dir(target)
            if ledger_path:
                active = load_ledger(ledger_path)
                for name in sorted(f for f in __import__("os").listdir(target) if f.endswith(".md")):
                    import os
                    with open(os.path.join(target, name), encoding="utf-8-sig", errors="replace") as f:
                        for cited in paths_in(f.read()):
                            key = __import__("os").path.normpath(cited)
                            if key not in active:
                                problems.append(f"{name}: {cited}: not in claim ledger")
        else:
            print(USAGE); return 2
        for problem in problems:
            print("  -", problem)
        print("PASS" if not problems else f"FAIL ({len(problems)})")
        return 0 if not problems else 1
    elif mode == "claim":
        if len(argv) < 2:
            print(USAGE); return 2
        sub = argv[1]
        ledger_path = _flag(argv, "--ledger", DEFAULT_LEDGER)
        if sub == "add":
            rest = _strip_flags(argv[2:])
            if len(rest) < 2:
                print(USAGE); return 2
            try:
                rec = L.add(rest[0], rest[1], _flag(argv, "--cmd"),
                            _flag(argv, "--out"), "--mutable" in argv, ledger_path)
            except FileNotFoundError as ex:
                print("artifact not found:", ex); return 1
            print("added", rec["id"], "->", rec["artifact"]); return 0
        if sub == "verify":
            problems, n = L.verify(ledger_path)
            for p in problems:
                print("  -", p)
            print(f"entries={n} valid={n - len(problems)}")
            print("PASS" if not problems else f"FAIL ({len(problems)})")
            return 0 if not problems else 1
        if sub == "supersede":
            rest = _strip_flags(argv[2:])
            if not rest:
                print(USAGE); return 2
            L.supersede(rest[0], _flag(argv, "--reason", ""), ledger_path)
            print("superseded", rest[0]); return 0
        print(USAGE); return 2
    elif mode == "scan":
        roots = [a for a in _strip_flags(argv[1:]) if not a.startswith("--")]
        pat_file = _flag(argv, "--patterns")
        if not roots or not pat_file:
            print(USAGE); return 2
        with open(pat_file, encoding="utf-8") as f:
            patterns = [(p["pattern"], p.get("label", p["pattern"])) for p in json.load(f)]
        asserted, refuted, per_file = scan_claims(roots, patterns)
        if "--json" in argv:
            print(json.dumps({"asserted": asserted, "refuted": refuted, "files": per_file}, indent=1))
        else:
            total = sum(asserted.values())
            print(f"asserted={total} refuted={sum(refuted.values())} files={len(per_file)}")
            for k, v in sorted(asserted.items(), key=lambda kv: -kv[1]):
                print(f"  {v:4d}  {k}")
            for path, n in sorted(per_file.items(), key=lambda kv: -kv[1])[:10]:
                print(f"  {n:3d}  {path}")
        return 0 if not asserted else 1
    else:
        print(USAGE); return 2


if __name__ == "__main__":
    sys.exit(main())
