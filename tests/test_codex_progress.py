"""Check Codex progress instructions against the pinned pstack workflows."""

import re
import tomllib
import unittest

from native_plugins import CODEX, ROOT


class CodexProgress(unittest.TestCase):
    def test_progress_setup(self):
        entry = (CODEX / "skills/setup/SKILL.md").read_text()
        progress, models = entry.split("## Model setup", 1)
        example = re.search(r"```toml\n(.*?)```", progress, re.S)
        self.assertIsNotNone(example)
        self.assertEqual(
            tomllib.loads(example.group(1)), {"tools": {"update_plan": {"enabled": True}}}
        )
        self.assertIn("$CODEX_HOME/config.toml", progress)
        self.assertIn("Keep current", progress)
        self.assertIn("](./instructions.md)", models)

    def test_upstream_checklist_owners(self):
        upstream = ROOT / "upstream/pstack/skills"
        owners = {
            path.parent.name
            for path in upstream.glob("*/SKILL.md")
            if re.search(r"\btodolist\b", path.read_text())
        }
        self.assertEqual(owners, {"poteto-mode", "arena", "swarm", "figure-it-out"})
        for name in owners:
            with self.subTest(skill=name):
                source = (upstream / name / "SKILL.md").read_text()
                path = "mode/instructions.md" if name == "poteto-mode" else f"{name}/SKILL.md"
                body = (CODEX / "skills" / path).read_text()
                self.assertNotIn("todolist", body)
                if name == "poteto-mode":
                    start = body.split("## Playbooks\n", 1)[1].split("\n\n[", 1)[0]
                else:
                    start = body.split("## Phase A:", 1)[0]
                    phases = r"^## Phase [A-Z]: .+$"
                    self.assertEqual(
                        re.findall(phases, body, re.M), re.findall(phases, source, re.M)
                    )
                self.assertIn("`update_plan`", start)
                self.assertIn("in chat", start)

    def test_figure_it_out_expands_the_existing_plan(self):
        body = (CODEX / "skills/figure-it-out/SKILL.md").read_text()
        self.assertLess(body.index("Principles section"), body.index("## Phase A:"))
        design = body.split("## Phase B:", 1)[1].split("## Phase C:", 1)[0]
        self.assertIn("between the Phase C and Phase D entries", design)
