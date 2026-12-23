"""Check the Claude Code marketplace and native plugin components."""

import json
import re
import unittest

import yaml

from native_plugins import CLAUDE, CODEX, KIT_SKILLS, ROOT

SKILLS = CLAUDE / "skills"


class ClaudePackage(unittest.TestCase):
    def test_marketplace_and_native_components(self):
        catalog = json.loads((ROOT / ".claude-plugin/marketplace.json").read_text())
        self.assertEqual(catalog["name"], "devflow-claude")
        [entry] = catalog["plugins"]
        self.assertEqual(entry["name"], "devflow")
        self.assertEqual(ROOT / entry["source"], CLAUDE)
        manifest = json.loads((CLAUDE / ".claude-plugin/plugin.json").read_text())
        self.assertEqual(manifest["name"], entry["name"])
        self.assertTrue((CLAUDE / ".claude-plugin/icon.png").is_file())
        codex_manifest = json.loads((CODEX / "plugin.json").read_text())
        self.assertEqual(manifest["version"], codex_manifest["version"])
        self.assertEqual(
            {p.name for p in CLAUDE.iterdir()},
            {".claude-plugin", "LICENSE", "skills", "agents", "hooks"},
        )
        agents = {
            yaml.safe_load(p.read_text().split("---\n", 2)[1])["name"]: p.stem
            for p in (CLAUDE / "agents").glob("*.md")
        }
        self.assertEqual(agents, {"poteto-agent": "poteto-agent", "comment-sicko": "comment-sicko"})

    def test_native_skill_entries_and_commands(self):
        entries = {path.parent.name: path for path in SKILLS.glob("*/SKILL.md")}
        self.assertEqual(len(entries), 59)
        codex_entries = {p.parent.name for p in (CODEX / "skills").glob("*/SKILL.md")}
        self.assertEqual(entries.keys(), codex_entries - KIT_SKILLS)
        for name, path in entries.items():
            with self.subTest(skill=name):
                fields = yaml.safe_load(path.read_text().split("---\n", 2)[1])
                self.assertEqual(fields["name"], name)
                self.assertTrue(fields["description"].strip())
                self.assertIs(fields.get("disable-model-invocation", False), name != "setup")
        for path in CLAUDE.rglob("*.md"):
            text = path.read_text()
            self.assertNotRegex(
                text,
                r"\$devflow:|\$CODEX_HOME|\.agents/skills|agents/openai\.yaml|agent-transcripts/",
                str(path),
            )
            for name in re.findall(r"/devflow:([a-z0-9-]+)", text):
                if name not in ("principle-", "name"):
                    self.assertIn(name, entries, path)

    def test_workflow_resources(self):
        mode = SKILLS / "mode"
        for name in KIT_SKILLS:
            self.assertTrue((mode / "references" / f"{name}.md").is_file())
        self.assertFalse((mode / "scripts/history.py").exists())
        instructions = (mode / "instructions.md").read_text()
        self.assertIn("devflow:poteto-agent", instructions)
        self.assertIn("[role defaults](references/models.md)", instructions)
        self.assertIn("A cross-vendor opinion requires a different provider.", instructions)
        self.assertIn("devflow-models.md", (SKILLS / "setup/SKILL.md").read_text())
        help_text = (SKILLS / "help/instructions.md").read_text()
        self.assertIn("claude plugin install devflow@devflow-claude", help_text)
        self.assertIn("/devflow:mode", help_text)
