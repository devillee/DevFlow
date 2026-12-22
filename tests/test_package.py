"""Contract checks for the actual devflow distribution. Run after tools/build.py."""

import json
import re
import subprocess
import tempfile
import unittest
import zipfile
from pathlib import Path
from xml.etree import ElementTree

import yaml

from tools import build

ROOT = build.ROOT
DIST = ROOT / "dist"
MARKET = DIST / "codex"
PLUGIN = MARKET / "plugins/devflow"
SKILLS = PLUGIN / "skills"
LARGE = {"mode", "setup", "statechart", "help"}


def instructions(name):
    folder = SKILLS / name
    entry = (folder / "SKILL.md").read_text()
    if name in LARGE:
        return (folder / "instructions.md").read_text()
    return entry.split("---\n", 2)[2].removeprefix(build.ADAPTER)


class DevflowPackage(unittest.TestCase):
    def test_manifest_and_marketplace(self):
        catalog_path = MARKET / build.MARKETPLACE_MANIFEST
        self.assertEqual(
            catalog_path.read_bytes(), (ROOT / build.MARKETPLACE_MANIFEST).read_bytes()
        )
        catalog = json.loads(catalog_path.read_text())
        [item] = catalog["plugins"]
        self.assertEqual(catalog["name"], "devflow-codex")
        self.assertEqual(MARKET / item["source"]["path"], PLUGIN)
        manifest = json.loads((PLUGIN / "plugin.json").read_text())
        self.assertEqual(
            manifest["$schema"],
            "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json",
        )
        self.assertEqual(manifest["name"], item["name"])
        self.assertEqual(item["name"], "devflow")
        self.assertRegex(manifest["version"], r"^\d+\.\d+\.\d+$")
        openai = manifest["extensions"]["com.openai"]
        self.assertEqual(PLUGIN / openai["onboardingSkill"], SKILLS / "setup/SKILL.md")
        self.assertTrue((PLUGIN / openai["hooks"]).is_file())
        ui = openai["interface"]
        self.assertEqual(ui["displayName"], "devflow")
        self.assertEqual(ui["category"], "Developer Tools")
        self.assertTrue(0 < len(ui["shortDescription"]) <= 30)
        for key in ("composerIcon", "logo"):
            svg = ElementTree.parse(PLUGIN / ui[key]).getroot()
            self.assertEqual(svg.get("width"), svg.get("height"))
            self.assertGreaterEqual(int(svg.get("width")), 48)

    def test_entry_points(self):
        upstream = {
            p.parent.name for p in (build.UPSTREAM / "skills").glob("*/SKILL.md")
        }
        names = {p.parent.name for p in SKILLS.glob("*/SKILL.md")}
        self.assertEqual(len(names), 62)
        self.assertEqual(len(list(SKILLS.glob("*/agents/openai.yaml"))), 62)
        self.assertEqual(set(build.INTERFACES), names)
        self.assertEqual(build.SKILLS, upstream - {"make-bot-ui"})
        self.assertTrue(set(build.ENTRY_RULES["requiresAdapter"]) <= names)
        self.assertEqual(len([n for n in names if n.startswith("principle-")]), 24)
        self.assertEqual(
            names,
            (upstream - set(build.ALIASES) - {"make-bot-ui"})
            | {"mode", "setup", "help", "deslop", "control-ui", "control-cli"},
        )
        self.assertEqual(
            {p.parent.name for p in SKILLS.glob("*/instructions.md")}, LARGE
        )
        for name in names:
            with self.subTest(name=name):
                entry = SKILLS / name / "SKILL.md"
                text = entry.read_text()
                self.assertLessEqual(len(text.encode()), 8000)
                _, head, body = text.split("---\n", 2)
                fields = yaml.safe_load(head)
                self.assertEqual(fields["name"], name)
                self.assertEqual(set(fields), {"name", "description"})
                self.assertTrue(fields["description"].strip())
                self.assertLessEqual(len("devflow:" + name), 64)
                if name in LARGE:
                    self.assertIn("](./instructions.md)", body)
                    self.assertGreater(len(instructions(name)), 8000)
                if name in build.ENTRY_RULES["requiresAdapter"]:
                    self.assertIn("](../mode/references/codex.md)", body)
                metadata = yaml.safe_load(
                    (entry.parent / "agents/openai.yaml").read_text()
                )
                interface = build.INTERFACES[name]
                expected = {
                    "interface": {
                        "display_name": (
                            f"{interface['name_prefix']} {interface['display_name']}"
                        ),
                        "short_description": interface["short_description"],
                    }
                }
                if name != "setup" and name not in build.KIT_SKILLS:
                    expected["policy"] = {"allow_implicit_invocation": False}
                self.assertEqual(metadata, expected)

    def test_workflows_and_roles(self):
        src = build.UPSTREAM / "skills/poteto-mode"
        dst = SKILLS / "mode"
        self.assertEqual(
            (src / "worker.md").read_bytes(), (dst / "worker.md").read_bytes()
        )
        omitted = {"babysit", "shipping", "autopilot-full", "autopilot-stack"}
        upstream = {p.stem for p in (src / "playbooks").glob("*.md")}
        retained = {p.stem for p in (dst / "playbooks").glob("*.md")}
        self.assertEqual(len(upstream), 22)
        self.assertEqual(retained, upstream - omitted)
        self.assertEqual(len(retained), 18)
        callers = set()
        for file in (src / "playbooks").glob("*.md"):
            if file.stem in omitted:
                continue
            target = dst / "playbooks" / file.name
            source = (
                build.HOST / "overrides" / file.name if file.stem == "opening-a-pr" else file
            )
            result = target.read_text()
            self.check_bindings(
                "poteto-mode/playbooks/" + file.name, source.read_text(), result
            )
            if "Run [Opening a PR](opening-a-pr.md)" in result:
                callers.add(file.stem)
        self.assertEqual(
            callers,
            {
                "feature",
                "bug-fix",
                "refactoring",
                "perf-issue",
                "hillclimb",
                "visual-parity",
                "authoring-a-skill",
            },
        )
        for actor in build.ROLES:
            role = Path("agents") / (actor + ".md")
            self.check_bindings(
                role.as_posix(),
                (build.UPSTREAM / role).read_text(),
                (dst / "references/roles" / role.name).read_text(),
            )
        self.assertEqual(
            {p.name for p in (dst / "scripts").iterdir()},
            {"worktree-audit.sh", "history.py", "external_review.py"},
        )
        self.assertFalse((dst / "references/bugbot-triage.md").exists())
        for source in build.UPSTREAM.glob("skills/*/SKILL.md"):
            old = source.parent.name
            if old == "make-bot-ui":
                continue
            name = build.ALIASES.get(old, {}).get("name", old)
            original = source.read_text().split("---\n", 2)[2]
            result = instructions(name)
            # Reverse only the declared host tokens, independently of the renderer.
            if name == "help":
                original_links = re.findall(r"\]\(\.\./([^/]+)/SKILL.md\)", original)
                current_links = re.findall(r"\]\(\.\./([^/]+)/SKILL.md\)", result)
                self.assertEqual(
                    [
                        build.ALIASES.get(item, {}).get("name", item)
                        for item in original_links
                        if item != "make-bot-ui"
                    ],
                    [item for item in current_links if item not in build.KIT_SKILLS],
                )
                self.assertCountEqual(
                    [item for item in current_links if item in build.KIT_SKILLS],
                    build.KIT_SKILLS,
                )
                table_rows = [line for line in result.splitlines() if line.startswith("| ")]
                for skill in build.KIT_SKILLS:
                    self.assertTrue(
                        any(f"[`$devflow:{skill}`](../{skill}/SKILL.md)" in row for row in table_rows),
                        skill,
                    )
                self.assertEqual(original.count("## "), result.count("## "))
                continue
            self.check_bindings(old, original, result)
        self.assertIn(
            ".agents/skills/verify-<app>/SKILL.md",
            instructions("create-verification-skill"),
        )
        self.assertIn("## Playbooks", instructions("mode"))
        self.assertIn("### 8. Offer a formal verification skill", instructions("setup"))

    def check_bindings(self, old, original, result):
        for binding in reversed(build.BINDINGS):
            if old not in binding["targets"]:
                continue
            before, after = binding["from"], binding["to"]
            if not after:
                self.assertEqual(old, "setup-pstack")
                self.assertNotIn("alwaysApply:", result)
                original = original.replace(before, "")
            else:
                self.assertEqual(
                    result.count(after), binding["targets"][old], (old, after)
                )
                result = result.replace(after, before)
        self.assertEqual(original, result, old)

    def test_delivery_routes(self):
        index = instructions("mode").split("## Playbooks\n", 1)[1]
        routes = re.findall(r"\]\(playbooks/([a-z-]+)\.md\)", index)
        self.assertCountEqual(
            routes, [f.stem for f in (SKILLS / "mode/playbooks").glob("*.md")]
        )
        retired = r"(?i)\b(?:autopilot(?:-full|-stack)?|babysit(?:ting)?|make-bot-ui|bugbot|watch-pr)\b|\b(?:gh|origin)\s+pr\s+(?:create|view|list|checks|merge|edit|review|status|thread)\b|land the stack|twenty-two playbooks"
        for f in PLUGIN.rglob("*"):
            if f.suffix not in {".md", ".sh", ".py", ".json"}:
                continue
            text = f.read_text()
            if f.name == "investigation.md":
                self.assertIn("No PR, no babysit", text)
                text = text.replace("No PR, no babysit", "")
            self.assertNotRegex(text, retired, str(f))
        self.assertIn("Never open a PR or push", instructions("reflect"))
        self.assertIn(
            "No PR and no push", (SKILLS / "mode/playbooks/pause-safely.md").read_text()
        )
        self.assertIn("Every Gerrit push requires", instructions("mode"))
        help_text = instructions("help")
        for resource in (
            "references/recipes.md",
            "references/prompting.md",
            "../mode/playbooks/opening-a-pr.md",
            "../mode/playbooks/autonomous-run.md",
            "../mode/instructions.md#principles",
            "../deslop/SKILL.md",
            "../control-ui/SKILL.md",
            "../control-cli/SKILL.md",
        ):
            self.assertIn(f"]({resource})", help_text)
        self.assertIn(
            "codex plugin marketplace add https://github.com/devillee/DevFlow.git --ref main",
            help_text,
        )
        self.assertIn("codex plugin add devflow@devflow-codex", help_text)
        self.assertIn(
            "Every Gerrit push requires explicit user confirmation", help_text
        )
        for skill in ("automate-me", "maintain-verification-skill"):
            self.assertEqual(
                instructions(skill).count("../mode/playbooks/opening-a-pr.md"), 1
            )

    def test_gerrit_confirmation_and_scope(self):
        # Check the installed instructions separately from the source-copy test.
        delivery = (SKILLS / "mode/playbooks/opening-a-pr.md").read_text()
        steps = [
            "Preview the exact review.",
            "Wait for the user's explicit confirmation of this exact push.",
            "Recheck and send once.",
            "Read back and stop.",
        ]
        positions = [delivery.index(step) for step in steps]
        self.assertEqual(positions, sorted(positions))
        for requirement in (
            "isolated worktree off the confirmed base",
            "including dependencies",
            "Without confirmation, stop at the preview.",
            "target tip, ordered outgoing SHAs and current review revisions",
            "Any change invalidates confirmation.",
            "refs/for/<target-branch>",
            "Do not retry automatically or reuse confirmation.",
        ):
            self.assertIn(requirement, delivery)
        adapter = (SKILLS / "mode/references/codex.md").read_text()
        self.assertIn("](../playbooks/opening-a-pr.md)", adapter)
        self.assertIn("skills/mode/scripts/history.py", adapter)
        for name in build.KIT_SKILLS:
            self.assertIn(f"[{name}](../../{name}/SKILL.md)", adapter)
        for role in ("comment-sicko", "poteto-agent"):
            self.assertIn(f"skills/mode/references/roles/{role}.md", adapter)
        self.assertIn("delegates, retries and unattended tasks", adapter)
        self.assertIn("Never fall back to GitHub or Origin PR operations", adapter)
        for name in ("mode", "why", "interrogate", "blast-radius", "recall", "ketchup"):
            self.assertIn(build.ADAPTER, (SKILLS / name / "SKILL.md").read_text())

    def test_links_and_names(self):
        for file in PLUGIN.rglob("*.md"):
            text = file.read_text()
            if (
                file.name == "README.md"
                or "guide" in file.parts
                or "help" in file.parts
            ):
                self.assertNotRegex(
                    text, r"(?i)\b(?:pstack|poteto(?!-agent))\b", str(file)
                )
                self.assertNotIn("devflow-agent", text)
            self.assertNotIn(".agents/skills$", text)
            self.assertNotRegex(
                text,
                r"docs/(?:guide|harness)/|codex/history\.py|cursor-team-kit/skills/|agents/(?:comment-sicko|poteto-agent)\.md|\.\./\.\./README\.md",
            )
            for href in re.findall(r"\]\(([^)\s]+)\)", text):
                path = href.split("#")[0].split("?")[0]
                if not path or re.match("[a-z]+:", path):
                    continue
                target = (file.parent / path).resolve()
                self.assertTrue(
                    target.is_relative_to(PLUGIN) and target.exists(), (file, href)
                )
            for name in re.findall(r"\$devflow:([a-z0-9-]+)", text):
                if name not in ("principle-", "name"):
                    self.assertTrue(
                        (SKILLS / name / "SKILL.md").is_file(), (file, name)
                    )

    def test_external_files_and_archive(self):
        self.assertEqual(
            {p.name for p in PLUGIN.iterdir()},
            {"LICENSE", "plugin.json", "skills", "assets", "hooks"},
        )
        self.assertEqual(
            {p.name for p in (PLUGIN / "assets").iterdir()}, {"devflow.svg"}
        )
        for name in ("control-ui", "control-cli", "deslop"):
            source = build.KIT / f"skills/{name}/SKILL.md"
            self.check_bindings(
                name, source.read_text().split("---\n", 2)[2], instructions(name)
            )
            self.assertFalse((SKILLS / f"mode/references/{name}.md").exists())
            self.assertIn(f"[{name}](../{name}/SKILL.md)", instructions("mode"))
        for source in (
            build.HOST / "NOTICE.md",
            build.UPSTREAM / "LICENSE",
            build.KIT / "LICENSE",
        ):
            self.assertIn(source.read_bytes(), (PLUGIN / "LICENSE").read_bytes())
        with zipfile.ZipFile(DIST / build.ARCHIVE) as archive:
            expected = {
                p.relative_to(PLUGIN).as_posix()
                for p in PLUGIN.rglob("*")
                if p.is_file()
            }
            self.assertEqual(len(expected), 223)
            self.assertEqual(sorted(expected), sorted(archive.namelist()))
            self.assertEqual(expected, set(build.runtime_files()))
            self.assertNotIn("codex/upstream.lock.json", expected)
            self.assertNotIn("skills/statechart/scripts/tsconfig.json", expected)
            self.assertEqual(
                {n for n in expected if n.endswith("README.md")},
                {
                    "skills/create-verification-skill/references/feature-map-example/README.md"
                },
            )
            self.assertIn("plugin.json", expected)
            for item in archive.infolist():
                p = PLUGIN / item.filename
                self.assertFalse(p.is_symlink())
                self.assertNotRegex(
                    item.filename,
                    r"(^|/)(\.agents|\.git|\.DS_Store|node_modules|test|automations|marketplace\.json|\.claude-plugin)(/|$)",
                )
                self.assertEqual(
                    (item.external_attr >> 16) & 0o111, p.stat().st_mode & 0o111
                )
                self.assertEqual(archive.read(item), p.read_bytes())

    def test_rebuild(self):
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp)
            build.build(out)
            self.assertEqual(
                (DIST / build.ARCHIVE).read_bytes(), (out / build.ARCHIVE).read_bytes()
            )

    def test_bundled_log_helper(self):
        with tempfile.TemporaryDirectory() as temp:
            dest = Path(temp) / "trace.tsv"
            tool = SKILLS / "show-me-your-work/scripts/log.sh"
            for phase in ["baseline", "verification"]:
                subprocess.run(
                    [tool, dest, phase, "=test", "a\tb", "line\nbreak", "pass"],
                    check=True,
                )
            rows = dest.read_text().splitlines()
            self.assertEqual(len(rows), 3)
            self.assertEqual(
                rows[2].split("\t")[1:],
                ["verification", "'=test", "a b", "line break", "pass"],
            )
