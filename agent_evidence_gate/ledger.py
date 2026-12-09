"""L3 - claim ledger: record evidence at claim time; detect later edits."""
from __future__ import annotations
import os
from .core import DEFAULT_LEDGER, append_record, load_ledger, new_id, sha256_file


def add(claim: str, artifact: str, command: str | None = None,
        output: str | None = None, mutable: bool = False,
        ledger: str = DEFAULT_LEDGER):
    if not os.path.exists(artifact):
        raise FileNotFoundError(artifact)
    record = {
        "id": new_id(claim, artifact),
        "claim": claim,
        "artifact": os.path.normpath(artifact),
        "artifact_sha256": None if mutable else sha256_file(artifact),
        "mutable": bool(mutable),
        "command": command,
        "output_sha256": sha256_file(output) if output and os.path.exists(output) else None,
    }
    return append_record(record, ledger)


def verify(ledger: str = DEFAULT_LEDGER):
    active = load_ledger(ledger)
    problems = []
    for artifact, expected in active.items():
        if not os.path.exists(artifact):
            problems.append(f"{artifact}: missing artifact")
            continue
        if expected is None:
            continue
        if sha256_file(artifact) != expected:
            problems.append(f"{artifact}: hash changed since claim")
    return problems, len(active)


def supersede(target_id: str, reason: str = "", ledger: str = DEFAULT_LEDGER):
    return append_record({"type": "supersede", "target": target_id, "reason": reason}, ledger)
