"""Independently check the pin, generated content and workspace scoping."""

import os
import re
import shutil
import subprocess
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

import yaml

from adapters.codex import history
from tools import build


class Integrity(unittest.TestCase):
    def test_official_git_tree_and_mode_drift(self):
        # Use Git itself as an oracle, not the generator's tree calculation.
        with tempfile.TemporaryDirectory() as td:
            mirror = Path(td) / "source"
            shutil.copytree(
                build.UPSTREAM, mirror, ignore=shutil.ignore_patterns(*build.IGNORED)
            )
            self.assertEqual(
                sum(f.is_file() for f in mirror.rglob("*")),
                build.LOCK["pstack"]["files"],
            )

            def git(*args):
                return subprocess.check_output(
                    ["git", "-C", str(mirror), *args],
                    env={
                        "PATH": os.environ["PATH"],
                        "HOME": td,
                        "GIT_CONFIG_NOSYSTEM": "1",
                    },
                    text=True,
                ).strip()

            git("init", "-q", "--object-format=sha1")
            git("add", "-f", ".")
            self.assertEqual(git("write-tree"), build.LOCK["pstack"]["tree"])
            source = Path(td) / "copied"
            shutil.copytree(mirror, source, ignore=shutil.ignore_patterns(".git"))
            build.verify_tree(source)
            script = source / "skills/show-me-your-work/scripts/log.sh"
            script.chmod(0o644)
            with self.assertRaises(ValueError):
                build.verify_tree(source)
            script.chmod(0o755)
            book = source / "skills/poteto-mode/playbooks/investigation.md"
            book.write_bytes(book.read_bytes() + b"\n")
            with self.assertRaises(ValueError):
                build.verify_tree(source)

    def test_ambiguous_host_replacement(self):
        for rule in build.BINDINGS:
            for target in rule["targets"]:
                with self.subTest(target=target, reason=rule["reason"]):
                    if target == "poteto-mode/playbooks/opening-a-pr.md":
                        source = build.HOST / "overrides/opening-a-pr.md"
                    elif target.startswith("agents/"):
                        source = build.UPSTREAM / target
                    else:
                        tree = build.KIT if target in build.KIT_SKILLS else build.UPSTREAM
                        source = tree / "skills" / target
                    body = (
                        source.read_text()
                        if source.is_file()
                        else (source / "SKILL.md").read_text().split("---\n", 2)[2]
                    )
                    with self.assertRaises(ValueError):
                        build.bind_body(target, body + "\n" + rule["from"])

    def test_modified_archive_or_local_distribution_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            out = Path(td)
            build.build(out)
            playbooks = out / "codex/plugins/devflow/skills/mode/playbooks"
            a, b = playbooks / "bug-fix.md", playbooks / "feature.md"
            first, second = a.read_bytes(), b.read_bytes()
            a.write_bytes(second)
            b.write_bytes(first)
            with self.assertRaisesRegex(ValueError, "Marketplace"):
                build.check(out)
            a.write_bytes(first)
            b.write_bytes(second)
            with zipfile.ZipFile(out / build.ARCHIVE, "a") as package:
                package.writestr("extra.txt", "not a plugin component")
            with self.assertRaisesRegex(ValueError, "ZIP"):
                build.check(out)

    def test_marketplace_sync_replaces_generated_package(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            out = root / "dist"
            build.build(out)
            build.sync_marketplace(out, root)

            catalog = root / build.MARKETPLACE_MANIFEST
            catalog.parent.mkdir(parents=True)
            catalog.write_text("repository catalog")
            plugin = root / build.PLUGIN_DIR
            stale = plugin / "removed.md"
            stale.write_text("old plugin file")
            sibling = plugin.parent / "other-plugin"
            sibling.mkdir()
            (sibling / "plugin.json").write_text("other plugin")

            rename = Path.rename

            def fail_install(source, destination):
                if destination == plugin and source.name == plugin.name:
                    raise PermissionError("Cannot install the staged package")
                return rename(source, destination)

            with (
                patch.object(Path, "rename", fail_install),
                self.assertRaises(PermissionError),
            ):
                build.sync_marketplace(out, root)
            self.assertTrue(stale.is_file())

            build.sync_marketplace(out, root)
            market = out / "codex"
            self.assertEqual(
                build.git_object(plugin), build.git_object(market / build.PLUGIN_DIR)
            )
            claude_dir = build.MARKETPLACES["claude"][1]
            self.assertEqual(
                build.git_object(root / claude_dir),
                build.git_object(out / "claude" / claude_dir),
            )
            self.assertEqual(catalog.read_text(), "repository catalog")
            self.assertFalse(stale.exists())
            self.assertEqual((sibling / "plugin.json").read_text(), "other plugin")

    def test_unlisted_files_stay_out_after_repin(self):
        # Emulate a reviewed new Git tree in a sandbox. Pinning and packaging
        # are separate decisions, even for a new script in an existing skill.
        original = build.runtime_files()
        with tempfile.TemporaryDirectory() as td:
            upstream, host = Path(td) / "pstack", Path(td) / "host"
            shutil.copytree(build.UPSTREAM, upstream)
            shutil.copytree(build.HOST, host)
            for name in (
                "agents/extra.md",
                "skills/extra/SKILL.md",
                "skills/why/example.md",
                "skills/poteto-mode/playbooks/extra.md",
                "skills/poteto-mode/scripts/extra.sh",
                "skills/poteto-help/references/example.md",
                "skills/statechart/scripts/lean/extra.ts",
            ):
                file = upstream / name
                file.parent.mkdir(parents=True, exist_ok=True)
                file.write_text("unlisted")
            (host / "assets/dev-only.svg").write_text("unlisted")
            with (
                patch.object(build, "UPSTREAM", upstream),
                patch.object(build, "MODE", upstream / "skills/poteto-mode"),
                patch.object(build, "HOST", host),
                patch.dict(build.LOCK["pstack"], tree=build.git_object(upstream).hex()),
            ):
                self.assertEqual(build.runtime_files(), original)
                (host / "assets/devflow.svg").rename(host / "assets/renamed.svg")
                with self.assertRaisesRegex(ValueError, "devflow.svg"):
                    build.runtime_files()

    def test_duplicate_and_escaping_paths_rejected(self):
        for rel in ("worker.md", "../outside"):
            with (
                self.subTest(rel=rel),
                patch.dict(
                    build.ENTRY_RULES["resources"], {"poteto-mode": ["worker.md", rel]}
                ),
                self.assertRaisesRegex(ValueError, "runtime path"),
            ):
                build.runtime_files()

    def test_helpers_and_policy_match_sources(self):
        skills = build.ROOT / "dist/codex/plugins/devflow/skills"
        for source in (build.UPSTREAM / "skills").glob("*/SKILL.md"):
            orig = source.parent.name
            if orig == "make-bot-ui":
                self.assertFalse((skills / orig).exists())
                continue
            name = build.ALIASES.get(orig, {}).get("name", orig)
            target = skills / name
            manual = (
                "disable-model-invocation: true"
                in source.read_text().split("---\n", 2)[1].splitlines()
            )
            metadata = yaml.safe_load((target / "agents/openai.yaml").read_text())
            implicit = metadata.get("policy", {}).get("allow_implicit_invocation", True)
            self.assertIs(implicit, not manual, orig)
            for rel in build.ENTRY_RULES["resources"].get(orig, []):
                resource = source.parent / rel
                resource_key = f"{orig}/{rel}"
                expected = (
                    build.bind_body(resource_key, resource.read_text()).encode()
                    if resource_key in build.SKILL_LINKS
                    else resource.read_bytes()
                )
                self.assertEqual(expected, (target / rel).read_bytes(), rel)
                self.assertEqual(
                    (source.parent / rel).stat().st_mode & 0o111,
                    (target / rel).stat().st_mode & 0o111,
                    rel,
                )
        for name, source in (
            ("history.py", build.HOST / "history.py"),
            ("worktree-audit.sh", build.HOST / "overrides/worktree-audit.sh"),
        ):
            target = skills / "mode/scripts" / name
            self.assertEqual(target.read_bytes(), source.read_bytes())
            self.assertEqual(
                target.stat().st_mode & 0o111, source.stat().st_mode & 0o111
            )

    def test_statechart_dependencies(self):
        # Follow the CLI imports, subprocess entry points and Lean extractor
        # independently of the allowlist, including files loaded at runtime.
        src = build.UPSTREAM / "skills/statechart/scripts"
        dst = build.ROOT / "dist/codex/plugins/devflow/skills/statechart/scripts"
        paths = set()
        pending = [src / "statechart.ts"]
        while pending:
            current = pending.pop()
            if current in paths:
                continue
            paths.add(current)
            for rel in re.findall(
                r"""["'](\.{1,2}/[^"']+\.ts|worker\.ts|janitor\.ts|Extract\.lean)["']""",
                current.read_text(),
            ):
                pending.append((current.parent / rel).resolve())
        self.assertEqual(len(paths), 50)
        self.assertEqual(
            {file.relative_to(src) for file in paths}
            | {Path("statechart"), Path("package.json")},
            {file.relative_to(dst) for file in dst.rglob("*") if file.is_file()},
        )
        self.assertEqual((dst / "package.json").read_text(), '{"type":"module"}\n')


class History(unittest.TestCase):
    def test_paged_transcript_and_scope(self):
        seen = []

        def call(method, params):
            seen.append((method, params))
            if method == "thread/list":
                self.assertEqual(params["cwd"], ["/repo"])
                self.assertTrue(params["archived"])
                self.assertIn("subAgentThreadSpawn", params["sourceKinds"])
                if "cursor" not in params:
                    return {
                        "data": [{"cwd": "/repo-extra", "id": "unrelated"}],
                        "nextCursor": "page2",
                    }
                return {
                    "data": [{"cwd": "/repo", "id": "matching", "preview": "private"}]
                }
            self.assertEqual(
                (method, params["threadId"], params["itemsView"]),
                ("thread/turns/list", "matching", "full"),
            )
            if "cursor" in params:
                return {"data": [{"turn": 2}]}
            return {"data": [{"turn": 1}], "nextCursor": "more"}

        with self.assertRaises(ValueError):
            list(history.history(call, {"/repo"}, True, True, "unrelated"))
        self.assertEqual([name for name, _ in seen], ["thread/list", "thread/list"])
        [meta] = list(history.history(call, {"/repo"}, True, True))
        self.assertNotIn("preview", meta)
        self.assertEqual(
            list(history.history(call, {"/repo"}, True, True, "matching")),
            [{"turn": 1}, {"turn": 2}],
        )
