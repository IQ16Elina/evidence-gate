import json, os, tempfile, unittest
from pathlib import Path

from agent_evidence_gate.presence import check_anchor, check_state
from agent_evidence_gate.relevance import check_dir
from agent_evidence_gate import ledger as L


class AnchorTests(unittest.TestCase):
    def test_anchor_required(self):
        self.assertEqual(check_anchor("GOAL-ANCHOR: abc123\nbody"), [])
        self.assertEqual(check_anchor("body only"), ["missing GOAL-ANCHOR line"])


class StateTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.addCleanup(self.tmp.cleanup)

    def _write(self, text):
        p = self.dir / "state.md"
        p.write_text(text, encoding="utf-8")
        return str(p)

    def test_complete_state_passes(self):
        art = self.dir / "a.md"; art.write_text("x", encoding="utf-8")
        p = self._write("## GOAL\ng\n## ACTIVE\n- none\n## DONE\n- did it a.md\n## SUPERSEDED\n")
        self.assertEqual(check_state(p), [])

    def test_done_without_path_fails(self):
        p = self._write("## GOAL\ng\n## ACTIVE\n- x\n## DONE\n- did something\n## SUPERSEDED\n")
        self.assertTrue(any("without artifact path" in m for m in check_state(p)))

    def test_missing_section_fails(self):
        p = self._write("## GOAL\ng\n")
        problems = check_state(p)
        self.assertTrue(any("missing section: DONE" in m for m in problems))


class RelevanceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.addCleanup(self.tmp.cleanup)

    def test_burst_without_new_artifacts_fails(self):
        art = self.dir / "old.md"; art.write_text("x", encoding="utf-8")
        for i in range(3):
            (self.dir / f"r{i}.md").write_text(f"GOAL-ANCHOR: a\nverified 100 keys in old.md", encoding="utf-8")
        problems = check_dir(str(self.dir))
        self.assertTrue(problems)

    def test_fresh_artifact_passes(self):
        for i in range(3):
            art = self.dir / f"new{i}.md"
            art.write_text("work", encoding="utf-8")
            reply = self.dir / f"r{i}.md"
            reply.write_text(f"GOAL-ANCHOR: a\nverified 100 keys in new{i}.md", encoding="utf-8")
            os.utime(art, (reply.stat().st_mtime + 1, reply.stat().st_mtime + 1))
        self.assertEqual(check_dir(str(self.dir)), [])


class LedgerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.addCleanup(self.tmp.cleanup)
        self.led = str(self.dir / "ledger.jsonl")
        self.art = self.dir / "artifact.md"

    def test_add_verify_and_detect_edit(self):
        self.art.write_text("v1", encoding="utf-8")
        rec = L.add("claim one", str(self.art), ledger=self.led)
        problems, n = L.verify(self.led)
        self.assertEqual((problems, n), ([], 1))
        self.art.write_text("v2", encoding="utf-8")
        problems, _ = L.verify(self.led)
        self.assertTrue(any("hash changed" in p for p in problems))

    def test_mutable_ignores_hash(self):
        self.art.write_text("v1", encoding="utf-8")
        L.add("growing db", str(self.art), mutable=True, ledger=self.led)
        self.art.write_text("v2", encoding="utf-8")
        problems, _ = L.verify(self.led)
        self.assertEqual(problems, [])

    def test_supersede_deactivates(self):
        self.art.write_text("v1", encoding="utf-8")
        rec = L.add("claim", str(self.art), ledger=self.led)
        self.art.write_text("v2", encoding="utf-8")
        L.supersede(rec["id"], "artifact edited", self.led)
        problems, n = L.verify(self.led)
        self.assertEqual((problems, n), ([], 0))


if __name__ == "__main__":
    unittest.main()
