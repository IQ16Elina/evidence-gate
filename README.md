# evidence-gate

Mechanical evidence checks for AI agent output. Three levels, one command, no model calls.

```
pip install evidence-gate
```

## Why

Agents produce claims: "tests pass", "the run found the key", "the file says 8.5M entries". Most of those
claims are never tied to an artifact, and some are simply false. evidence-gate makes the tie mechanical.

| level | question | check |
|---|---|---|
| **L1 presence** | is there an anchor and does every DONE line point at a real file? | `check anchor`, `check state` |
| **L2 relevance** | is the cited artifact *from this round*, or a ritual repeat? | `check dir` |
| **L3 ledger** | was this exact artifact version claimed, and is it unchanged since? | `claim add/verify` |
| **scan** | are previously-disproven statements still asserted? | `scan` |

## Quick start

```bash
# L1: a reply must carry an anchor line
evidence-gate check anchor reply.md

# L1: a state file must have GOAL/ACTIVE/DONE/SUPERSEDED and DONE lines must cite real files
evidence-gate check state PROJECT_STATE.md

# L2: a set of replies must cite artifacts created during the run, not the same file 30 times
evidence-gate check dir replies/

# L3: record evidence at claim time, then verify nothing changed
evidence-gate claim add "db has 8.5M entries" data/db.bin --cmd "engine -info"
evidence-gate claim verify

# scan a corpus for statements you already disproved
evidence-gate scan docs/ --patterns examples/patterns.example.json
```

Exit codes: `0` pass, `1` problems found, `2` usage error - so it drops straight into CI.

## What the levels actually catch

- **L1** catches the cheapest failure: a claim with no artifact, or a state file whose DONE items name files
  that do not exist.
- **L2** catches *ritual compliance*: 30 replies that all cite the same unchanged file. A presence-only gate
  passes those; the freshness test does not.
- **L3** catches drift: the artifact was edited after the claim, or the claim cited something never recorded.
  `--mutable` exists for files that legitimately grow (databases, logs); `claim supersede` retires an old
  claim without deleting it.
- **scan** turns a project's own correction list into a regression test; it separates statements still
  *asserted* from ones the corpus already *refutes*.

## Design notes

- No model calls, no network, no dependencies. Everything is local regex, hashing and mtime arithmetic.
- The claim ledger is append-only JSONL; superseding never deletes history.
- Patterns for `scan` are user-supplied, so the tool stays generic.

## Scope

These are heuristics, not proofs. L2 measures recency, not correctness; L3 proves an artifact did not change,
not that it means what the claim says. Use them to make dishonesty *visible*, not to certify truth.

## Licence

MIT.
