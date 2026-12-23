"""Check marketplace paths, bundled resources and Codex skill entry points."""

import json
import os
import re
import shlex
import subprocess
import tempfile
import unittest
from pathlib import Path
from urllib.parse import unquote, urlsplit
from xml.etree import ElementTree

import yaml

from native_plugins import CLAUDE, CODEX, KIT_SKILLS, ROOT

SKILLS = CODEX / "skills"
LONG_SKILLS = {"mode", "setup", "statechart", "help"}


class NativePlugins(unittest.TestCase):
    def test_native_layout(self):
        self.assertEqual(set((ROOT / "plugins").iterdir()), {CODEX, CLAUDE})
        for plugin in (CODEX, CLAUDE):
            with self.subTest(plugin=plugin.name):
                self.assertFalse(plugin.is_symlink())
                for path in plugin.rglob("*"):
                    self.assertFalse(path.is_symlink(), path)
                for script in (
                    "mode/scripts/worktree-audit.sh",
                    "show-me-your-work/scripts/log.sh",
                    "statechart/scripts/statechart",
                ):
                    path = plugin / "skills" / script
                    self.assertTrue(path.is_file() and os.access(path, os.X_OK), path)

    def test_relative_links(self):
        documents = [ROOT / "README.md", ROOT / "AGENTS.md", *ROOT.glob("docs/*.md")]
        for root, paths in (
            (ROOT, documents),
            (CODEX, CODEX.rglob("*.md")),
            (CLAUDE, CLAUDE.rglob("*.md")),
        ):
            for path in paths:
                for href in re.findall(r"\]\(([^)\s]+)\)", path.read_text()):
                    link = urlsplit(href)
                    if link.scheme or link.netloc:
                        continue
                    target = (path.parent / unquote(link.path)).resolve() if link.path else path
                    self.assertTrue(target.is_relative_to(root) and target.exists(), (path, href))
                    if link.fragment and target.suffix == ".md":
                        headings = re.findall(r"^#{1,6} +(.+?) *#*$", target.read_text(), re.M)
                        anchors = {
                            re.sub(r"[^\w -]", "", heading).lower().replace(" ", "-")
                            for heading in headings
                        }
                        self.assertIn(unquote(link.fragment), anchors, (path, href))

    def test_playbook_and_principle_indexes(self):
        upstream = ROOT / "upstream/pstack/skills/poteto-mode/playbooks"
        playbooks = {p.stem for p in upstream.glob("*.md")}
        for plugin in (CODEX, CLAUDE):
            with self.subTest(plugin=plugin.name):
                skills = plugin / "skills"
                mode = skills / "mode"
                instructions = (mode / "instructions.md").read_text()
                index = instructions.split("## Playbooks\n", 1)[1]
                files = {p.stem for p in (mode / "playbooks").glob("*.md")}
                if plugin == CODEX:
                    self.assertEqual(files, playbooks)
                    routes = re.findall(r"\]\(playbooks/([a-z-]+)\.md\)", index)
                else:
                    self.assertEqual(len(files), 18)
                    self.assertEqual(files, playbooks - {"autopilot-full", "autopilot-stack", "babysit", "shipping"})
                    titles = index.strip().split("\n\n")[-1].rstrip(".").split(", ")
                    routes = [title.lower().replace(" ", "-") for title in titles]
                self.assertCountEqual(routes, files)
                self.assertEqual(len(list(skills.glob("principle-*/SKILL.md"))), 24)

    def test_gerrit_confirmation_and_verification_gates(self):
        steps = (
            "Preview the exact review.",
            "Wait for the user's explicit confirmation of this exact push.",
            "Recheck and send once.",
            "Read back and stop.",
        )
        for plugin in (CODEX, CLAUDE):
            with self.subTest(plugin=plugin.name):
                skills = plugin / "skills"
                mode = skills / "mode"
                delivery = (mode / "playbooks/opening-a-pr.md").read_text()
                positions = [delivery.index(step) for step in steps]
                self.assertEqual(positions, sorted(positions))
                for requirement in (
                    "It never opens a GitHub or Origin PR.",
                    "isolated worktree off the confirmed base",
                    "If only local work was requested, stop here.",
                    "including dependencies",
                    "Without confirmation, stop at the preview.",
                    "target tip, ordered outgoing SHAs and current review revisions",
                    "Any change invalidates confirmation.",
                    "refs/for/<target-branch>",
                    "Never push directly to the target branch or force-push.",
                    "Do not retry automatically or reuse confirmation.",
                ):
                    self.assertIn(requirement, delivery)
                self.assertIn(
                    "Every Gerrit push requires the user's explicit confirmation of the exact preview",
                    (mode / "instructions.md").read_text(),
                )
                for name in ("feature", "bug-fix"):
                    self.assertIn(
                        '"Inconclusive" or wrong-surface is not a pass.',
                        (mode / "playbooks" / f"{name}.md").read_text(),
                    )

    def test_session_start_mode_setting(self):
        for plugin, variable, other_variable, root_token in (
            (CODEX, "CODEX_HOME", "CLAUDE_CONFIG_DIR", "PLUGIN_ROOT"),
            (CLAUDE, "CLAUDE_CONFIG_DIR", "CODEX_HOME", "CLAUDE_PLUGIN_ROOT"),
        ):
            with self.subTest(plugin=plugin.name), tempfile.TemporaryDirectory() as scratch:
                config = json.loads((plugin / "hooks/hooks.json").read_text())
                [group] = config["hooks"]["SessionStart"]
                [hook] = group["hooks"]
                self.assertRegex("startup", group["matcher"])
                self.assertEqual(hook["type"], "command")
                command = shlex.split(
                    hook["command"].replace("${" + root_token + "}", str(plugin))
                )
                self.assertEqual(Path(command[1]), plugin / "hooks/session-start.sh")
                if plugin == CODEX:
                    self.assertIn("${PLUGIN_ROOT}/hooks/session-start.ps1", hook["commandWindows"])
                    self.assertTrue((plugin / "hooks/session-start.ps1").is_file())
                profile = Path(scratch) / "Active profile"
                other = Path(scratch) / "Other profile"
                for directory in (profile, other):
                    directory.mkdir()
                (other / "devflow-mode").write_text("off\n")
                env = {
                    "HOME": scratch,
                    "PATH": os.environ["PATH"],
                    variable: str(profile),
                    other_variable: str(other),
                }
                setting = profile / "devflow-mode"
                routing = (plugin / "hooks/mode-routing.md").read_text().strip()
                mode_path = str(plugin / "skills/mode/SKILL.md")
                for value in (None, b"off\r\n", b"on\n"):
                    if value is not None:
                        setting.write_bytes(value)
                    output = subprocess.check_output(command, env=env, text=True, timeout=10)
                    if value == b"off\r\n":
                        self.assertEqual(output, "")
                    else:
                        self.assertIn(routing, output)
                        self.assertIn(mode_path, output)

    def test_external_review_entry_points(self):
        for plugin in (CODEX, CLAUDE):
            with self.subTest(plugin=plugin.name):
                skills = plugin / "skills"
                setup = (skills / "setup/SKILL.md").read_text()
                if plugin == CODEX:
                    self.assertIn(
                        "Setup section of [external review](../mode/references/external-review.md)",
                        setup,
                    )
                else:
                    self.assertIn("../mode/references/external-review.md#setup", setup)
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

    def test_bundled_log_helper(self):
        for plugin in (CODEX, CLAUDE):
            with self.subTest(plugin=plugin.name), tempfile.TemporaryDirectory() as temp:
                dest = Path(temp) / "trace.tsv"
                tool = plugin / "skills/show-me-your-work/scripts/log.sh"
                for phase in ("baseline", "verification"):
                    subprocess.run(
                        [tool, dest, phase, "=test", "a\tb", "line\nbreak", "pass"],
                        check=True,
                        timeout=10,
                    )
                rows = dest.read_text().splitlines()
                self.assertEqual(len(rows), 3)
                self.assertEqual(
                    rows[2].split("\t")[1:],
                    ["verification", "'=test", "a b", "line break", "pass"],
                )


class CodexPackage(unittest.TestCase):
    def test_manifest_and_marketplace(self):
        catalog = json.loads((ROOT / ".agents/plugins/marketplace.json").read_text())
        self.assertEqual(catalog["name"], "devflow-codex")
        [item] = catalog["plugins"]
        self.assertEqual(item["name"], "devflow")
        self.assertEqual(item["source"]["source"], "local")
        self.assertEqual(ROOT / item["source"]["path"], CODEX)
        self.assertEqual(
            set(p.name for p in CODEX.iterdir()),
            {"LICENSE", "plugin.json", "skills", "assets", "hooks", "agents"},
        )
        manifest = json.loads((CODEX / "plugin.json").read_text())
        self.assertEqual(
            manifest["$schema"], "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json"
        )
        self.assertEqual(manifest["name"], item["name"])
        self.assertRegex(manifest["version"], r"^\d+\.\d+\.\d+$")
        extension = manifest["extensions"]["com.openai"]
        self.assertEqual(CODEX / extension["onboardingSkill"], SKILLS / "setup/SKILL.md")
        self.assertEqual(CODEX / extension["hooks"], CODEX / "hooks/hooks.json")
        ui = extension["interface"]
        self.assertEqual(ui["displayName"], "devflow")
        self.assertEqual(ui["category"], "Developer Tools")
        self.assertTrue(0 < len(ui["shortDescription"]) <= 30)
        for key in ("composerIcon", "logo"):
            svg = ElementTree.parse(CODEX / ui[key]).getroot()
            self.assertEqual(svg.get("width"), svg.get("height"))
            self.assertGreaterEqual(int(svg.get("width")), 48)

    def test_skill_entry_points(self):
        skills = {p.parent.name: p for p in SKILLS.glob("*/SKILL.md")}
        metadata = {p.parents[1].name: p for p in SKILLS.glob("*/agents/openai.yaml")}
        self.assertEqual(len(skills), 62)
        self.assertEqual(metadata.keys(), skills.keys())
        self.assertEqual({p.parent.name for p in SKILLS.glob("*/instructions.md")}, LONG_SKILLS)
        self.assertTrue(KIT_SKILLS <= skills.keys())
        for name, path in skills.items():
            with self.subTest(skill=name):
                text = path.read_text()
                self.assertLessEqual(len(text.encode()), 8000)
                _, head, body = text.split("---\n", 2)
                fields = yaml.safe_load(head)
                self.assertRegex(name, r"^[a-z0-9]+(-[a-z0-9]+)*$")
                self.assertEqual(fields["name"], name)
                self.assertEqual(set(fields), {"name", "description"})
                self.assertTrue(fields["description"].strip())
                self.assertLessEqual(len("devflow:" + name), 64)
                if name in LONG_SKILLS:
                    self.assertIn("](./instructions.md)", body)
                    instructions = (path.parent / "instructions.md").read_text()
                    if name == "setup":
                        # Progress-only requests skip the separate model workflow.
                        upstream = ROOT / "upstream/pstack/skills/setup-pstack/SKILL.md"
                        headings = r"^### [1-8]\. .+$"
                        self.assertEqual(
                            re.findall(headings, instructions, re.M),
                            re.findall(headings, upstream.read_text(), re.M),
                        )
                    else:
                        self.assertGreater(len(instructions.encode()), 8000)
                settings = yaml.safe_load(metadata[name].read_text())
                interface = settings["interface"]
                self.assertTrue(interface["display_name"].startswith("Devflow:"))
                self.assertTrue(interface["short_description"].strip())
                implicit = settings.get("policy", {}).get("allow_implicit_invocation", True)
                self.assertIs(implicit, name == "setup" or name in KIT_SKILLS)

    def test_codex_delegation_resources(self):
        roles = {
            "playbook-worker": SKILLS / "mode/instructions.md",
            "comment-sicko": SKILLS / "no-comments/SKILL.md",
        }
        for role, caller in roles.items():
            with self.subTest(role=role):
                path = CODEX / "agents" / f"{role}.md"
                self.assertTrue(path.is_file())
                self.assertIn(f"](../../agents/{role}.md)", caller.read_text())
                for ref in re.findall(r"\]\(([^)]+)\)", path.read_text()):
                    self.assertTrue((path.parent / ref).is_file(), ref)

        upstream = ROOT / "upstream/pstack/agents/comment-sicko.md"
        rules = upstream.read_text().split("---\n", 2)[2].lstrip()
        rules = rules.replace("`/why` from the **why** skill", "[`$devflow:why`](../skills/why/SKILL.md)")
        self.assertEqual((CODEX / "agents/comment-sicko.md").read_text(), rules)

    def test_codex_section_links(self):
        sections = re.compile(r"(?i:\bthe) ([A-Z][\w :-]+?) section of \[[^\]]+\]\(([^)]+)\)")
        for path in CODEX.rglob("*.md"):
            body = path.read_text()
            for href in re.findall(r"\]\(([^)\s]+)\)", body):
                link = urlsplit(href)
                if not link.scheme and not link.netloc:
                    self.assertFalse(link.fragment, (path, href))
                    target = (path.parent / unquote(link.path)).resolve()
                    self.assertTrue(target.is_relative_to(CODEX) and target.exists(), (path, href))
            for heading, href in sections.findall(body):
                target = path.parent / href
                self.assertIn(f"## {heading}", target.read_text().splitlines(), (path, href))

    def test_codex_delegation_syntax(self):
        for path in SKILLS.rglob("*.md"):
            self.assertNotRegex(
                path.read_text(),
                r"subagent_type|run_in_background|`generalPurpose`|`Task`|Task tool|Task subagent",
                path,
            )

    def test_codex_workflow_resources(self):
        mode = SKILLS / "mode"
        mode_entry = (mode / "SKILL.md").read_text()
        mode_instructions = (mode / "instructions.md").read_text()
        self.assertIn("](playbooks/opening-a-pr.md)", mode_instructions)
        history = (mode / "references/history.md").read_text()
        self.assertIn("](../scripts/history.py)", history)
        self.assertIn("](../mode/references/history.md)", (SKILLS / "recall/SKILL.md").read_text())
        self.assertIn(
            "](../references/history.md)", (mode / "playbooks/session-pickup.md").read_text()
        )
        self.assertIn("$CODEX_HOME/devflow-models.md", (SKILLS / "setup/instructions.md").read_text())
        audit = (SKILLS / "show-me-your-work/SKILL.md").read_text()
        self.assertIn("Only after a verified independent review", audit)
        self.assertIn("mark the audit unmet", audit)
        for name in KIT_SKILLS:
            self.assertIn(f"[{name}](../{name}/SKILL.md)", mode_entry)
        help_text = (SKILLS / "help/instructions.md").read_text()
        for resource in (
            "references/recipes.md",
            "references/prompting.md",
            "../mode/playbooks/opening-a-pr.md",
            "../mode/playbooks/autonomous-run.md",
            "../mode/instructions.md",
        ):
            self.assertIn(f"]({resource})", help_text)
        self.assertIn("codex plugin add devflow@devflow-codex", help_text)
        self.assertIn("Each Gerrit push requires explicit confirmation of the exact preview", help_text)

    def test_codex_command_references(self):
        for path in CODEX.rglob("*.md"):
            for name in re.findall(r"\$devflow:([a-z0-9-]+)", path.read_text()):
                if name not in ("principle-", "name"):
                    self.assertTrue((SKILLS / name / "SKILL.md").is_file(), (path, name))
