"""Check the Claude Code marketplace and the installed workflow paths."""

import json
import os
import re
import shlex
import subprocess
import tempfile
import unittest
import zipfile
from pathlib import Path

import yaml

from tools import build, claude

DIST = build.ROOT / "dist"
MARKET = DIST / "claude"
PLUGIN = MARKET / claude.PLUGIN_DIR


class ClaudePackage(unittest.TestCase):
    def test_marketplace_and_native_components(self):
        catalog = json.loads((MARKET / claude.CATALOG).read_text())
        self.assertEqual(catalog["name"], "devflow-claude")
        [entry] = catalog["plugins"]
        self.assertEqual(MARKET / entry["source"], PLUGIN)
        manifest = json.loads((PLUGIN / ".claude-plugin/plugin.json").read_text())
        self.assertEqual(manifest["name"], entry["name"])
        self.assertEqual(manifest["version"], build.VERSION)
        self.assertEqual(
            {p.name for p in PLUGIN.iterdir()},
            {".claude-plugin", "LICENSE", "skills", "agents", "hooks"},
        )
        agents = {
            yaml.safe_load(p.read_text().split("---\n", 2)[1])["name"]
            for p in (PLUGIN / "agents").glob("*.md")
        }
        self.assertEqual(agents, {"poteto-agent", "comment-sicko"})

    def test_session_start_uses_claude_mode_setting(self):
        config = json.loads((PLUGIN / "hooks/hooks.json").read_text())
        [group] = config["hooks"]["SessionStart"]
        [hook] = group["hooks"]
        self.assertRegex("startup", group["matcher"])
        command = shlex.split(
            hook["command"].replace("${CLAUDE_PLUGIN_ROOT}", str(PLUGIN))
        )
        mode_path = str(PLUGIN / "skills/mode/SKILL.md")
        with tempfile.TemporaryDirectory() as scratch:
            home = Path(scratch)
            claude_home = home / "Claude profile"
            claude_home.mkdir()
            codex_home = home / ".codex"
            codex_home.mkdir()
            (codex_home / "devflow-mode").write_text("off\n")
            env = {
                "HOME": str(home),
                "CLAUDE_CONFIG_DIR": str(claude_home),
                "CODEX_HOME": str(codex_home),
                "PATH": os.environ["PATH"],
            }
            self.assertIn(
                mode_path, subprocess.check_output(command, env=env, text=True)
            )
            setting = claude_home / "devflow-mode"
            setting.write_bytes(b"off\r\n")
            self.assertEqual(subprocess.check_output(command, env=env, text=True), "")
            setting.write_text("on\n")
            self.assertIn(
                mode_path, subprocess.check_output(command, env=env, text=True)
            )

    def test_invocation_and_playbooks(self):
        skills = PLUGIN / "skills"
        entries = {path.parent.name: path for path in skills.glob("*/SKILL.md")}
        self.assertEqual(entries.keys(), build.INTERFACES.keys() - set(build.KIT_SKILLS))
        for name in build.KIT_SKILLS:
            self.assertEqual(
                (skills / f"mode/references/{name}.md").read_bytes(),
                (build.KIT / f"skills/{name}/SKILL.md").read_bytes(),
            )
        for name, path in entries.items():
            with self.subTest(skill=name):
                fields = yaml.safe_load(path.read_text().split("---\n", 2)[1])
                self.assertEqual(fields["name"], name)
                self.assertEqual(
                    fields.get("disable-model-invocation", False), name != "setup"
                )
        self.assertEqual(
            {p.stem for p in (skills / "mode/playbooks").glob("*.md")},
            set(build.ENTRY_RULES["playbooks"]),
        )
        mode = (skills / "mode/instructions.md").read_text()
        self.assertIn("`devflow:poteto-agent`", mode)
        self.assertIn("[role defaults](references/models.md)", mode)
        delivery = "skills/mode/playbooks/opening-a-pr.md"
        self.assertEqual(
            (PLUGIN / delivery).read_bytes(),
            (build.HOST / "overrides/opening-a-pr.md").read_bytes(),
        )
        help_text = (skills / "help/instructions.md").read_text()
        self.assertIn("claude plugin install devflow@devflow-claude", help_text)
        self.assertIn("`/devflow:mode`", help_text)

    def test_external_review_entry_points(self):
        for plugin in (DIST / "codex" / build.PLUGIN_DIR, PLUGIN):
            with self.subTest(plugin=plugin.name):
                skills = plugin / "skills"
                mode = skills / "mode"
                self.assertEqual(
                    (mode / "scripts/external_review.py").read_bytes(),
                    (build.SHARED / "external_review.py").read_bytes(),
                )
                self.assertEqual(
                    (mode / "references/external-review.md").read_bytes(),
                    (build.SHARED / "external-review.md").read_bytes(),
                )
                self.assertIn(
                    "../mode/references/external-review.md#setup",
                    (skills / "setup/SKILL.md").read_text(),
                )
                consumers = {
                    "arena/SKILL.md": ("arena", "record the skip"),
                    "mode/playbooks/eval.md": (
                        "eval",
                        "skip the judge when deterministic checks decide the outcome",
                    ),
                    "show-me-your-work/SKILL.md": ("show-me-your-work", "audit unmet"),
                    "no-prose/SKILL.md": ("no-prose", "leave the ablation inconclusive"),
                }
                for path, (workflow, outcome_rule) in consumers.items():
                    with self.subTest(workflow=workflow):
                        text = (skills / path).read_text()
                        self.assertIn("external-review.md", text)
                        self.assertIn(f"workflow `{workflow}`", text)
                        self.assertIn(outcome_rule, text)

    def test_installed_links_and_archive(self):
        for path in PLUGIN.rglob("*.md"):
            text = path.read_text()
            self.assertNotRegex(
                text,
                r"\$devflow:|\$CODEX_HOME|\.agents/skills|agents/openai\.yaml|agent-transcripts/",
                str(path),
            )
            for href in re.findall(r"\]\(([^)\s]+)\)", text):
                rel = href.split("#")[0].split("?")[0]
                if rel and not re.match("[a-z]+:", rel):
                    target = (path.parent / rel).resolve()
                    self.assertTrue(
                        target.is_relative_to(PLUGIN) and target.exists(), (path, href)
                    )
        inventory = {
            p.relative_to(PLUGIN).as_posix() for p in PLUGIN.rglob("*") if p.is_file()
        }
        self.assertFalse((PLUGIN / "skills/mode/scripts/history.py").exists())
        _, _, filename = build.MARKETPLACES["claude"]
        with zipfile.ZipFile(DIST / filename) as archive:
            self.assertEqual(archive.namelist(), sorted(inventory))
            for entry in archive.infolist():
                path = PLUGIN / entry.filename
                self.assertEqual(archive.read(entry), path.read_bytes(), path)
                self.assertEqual(
                    (entry.external_attr >> 16) & 0o111, path.stat().st_mode & 0o111
                )
