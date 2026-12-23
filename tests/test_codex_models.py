"""Check role names and starting efforts against the pinned pstack defaults."""

import re
import unittest

from native_plugins import CODEX, ROOT


SKILLS = CODEX / "skills"
MODELS = SKILLS / "mode/references/models.md"


class CodexModels(unittest.TestCase):
    def test_role_defaults_match_upstream(self):
        setup = ROOT / "upstream/pstack/skills/setup-pstack/SKILL.md"
        defaults = setup.read_text().split("# budget: large (xhigh)\n", 1)[1].split("```", 1)[0]
        expected = []
        for line in defaults.strip().splitlines():
            role, models = line.split(": ", 1)
            efforts = re.findall(r"-(xhigh|high|medium|low)(?:-fast)?(?=,|$)", models)
            expected.append((role, ", ".join(efforts)))
        rows = re.findall(r"^\| ([^|]+) \| ([^|]+) \| ", MODELS.read_text(), re.M)
        self.assertEqual(rows[1:], expected)

    def test_model_consumers(self):
        consumers = {
            "mode/instructions.md": "judgment and prose",
            "setup/instructions.md": "$CODEX_HOME/devflow-models.md",
            "help/instructions.md": "$CODEX_HOME/devflow-models.md",
            "swarm/SKILL.md": "swarm workers",
            "arena/SKILL.md": "arena runners",
            "interrogate/SKILL.md": "interrogate reviewers",
        }
        for name in ("feature", "refactoring", "bug-fix", "perf-issue", "hillclimb", "eval"):
            role = "feature, refactoring" if name in ("feature", "refactoring") else name
            consumers[f"mode/playbooks/{name}.md"] = "swarm workers" if name == "eval" else role
        for path, role in consumers.items():
            with self.subTest(path=path):
                src = SKILLS / path
                body = src.read_text()
                self.assertIn(role, body)
                links = re.findall(r"\]\(([^)]+/models\.md)\)", body)
                self.assertIn(MODELS, [(src.parent / link).resolve() for link in links])
        self.assertIn("arena cross-judge pool", (SKILLS / "arena/SKILL.md").read_text())

    def test_no_cursor_model_bindings(self):
        for path in SKILLS.rglob("*.md"):
            self.assertNotRegex(
                path.read_text(),
                r"pstack-models\.mdc|claude-(opus|fable)-\d|gemini-4-neon-",
                path,
            )
