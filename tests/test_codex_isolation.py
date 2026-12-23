"""Check Codex isolation guidance without coupling it to the original host."""

import re
import unittest

from native_plugins import CODEX, ROOT


SKILLS = CODEX / "skills"
UPSTREAM = ROOT / "upstream/pstack/skills"


class CodexIsolation(unittest.TestCase):
    def test_parallel_work_references(self):
        guide = SKILLS / "mode/references/isolation.md"
        self.assertTrue(guide.is_file())
        for entry in (
            "arena/SKILL.md",
            "swarm/SKILL.md",
            "maintain-verification-skill/SKILL.md",
            "mode/instructions.md",
            "mode/playbooks/autopilot-full.md",
            "mode/playbooks/shipping.md",
            "help/instructions.md",
        ):
            with self.subTest(entry=entry):
                path = SKILLS / entry
                text = path.read_text()
                refs = re.findall(r"\]\(([^)]+/isolation\.md)\)", text)
                self.assertEqual([(path.parent / ref).resolve() for ref in refs], [guide])
                self.assertNotIn("Cursor cloud agent", text)
                self.assertNotIn("Launch all N before waiting", text)

    def test_fan_out_keeps_workflow_boundaries(self):
        for name in ("swarm", "arena"):
            with self.subTest(skill=name):
                current = (SKILLS / name / "SKILL.md").read_text()
                upstream = (UPSTREAM / name / "SKILL.md").read_text()
                phases = r"^## Phase [A-Z]: .+$"
                self.assertEqual(
                    re.findall(phases, current, re.M), re.findall(phases, upstream, re.M)
                )
                fan_out = current.split("## Phase B:", 1)[1].split("## Phase C:", 1)[0]
                self.assertIn("isolation.md", fan_out)
                self.assertIn("capacity", fan_out)
                self.assertIn("N-1", fan_out)
