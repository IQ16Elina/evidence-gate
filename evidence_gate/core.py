"""Shared helpers: artifact paths, sha256, ledger records."""
from __future__ import annotations
import hashlib, json, os, re, time

ARTIFACT_RE = re.compile(r"([A-Za-z0-9_.\/-]+\.(?:c|h|exe|py|md|bin|json|txt|log|html|gif|png|csv|whl|gz|zip))")
DEFAULT_LEDGER = os.environ.get("EVIDENCE_LEDGER", "evidence_ledger.jsonl")


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def paths_in(text: str):
    return [m.group(1) for m in ARTIFACT_RE.finditer(text)]


def load_ledger(path: str = DEFAULT_LEDGER):
    """Return active entries keyed by normalised artifact path."""
    out = {}
    if not path or not os.path.exists(path):
        return out
    raw = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                raw.append(json.loads(line))
    dead = {e["target"] for e in raw if e.get("type") == "supersede"}
    for e in raw:
        if e.get("type") == "supersede" or "artifact" not in e or e.get("id") in dead:
            continue
        out[os.path.normpath(e["artifact"])] = e.get("artifact_sha256")
    return out


def append_record(record: dict, path: str = DEFAULT_LEDGER) -> dict:
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(record) + "\n")
    return record


def new_id(text: str, artifact: str) -> str:
    return hashlib.sha256((text + artifact + str(time.time())).encode()).hexdigest()[:12]
