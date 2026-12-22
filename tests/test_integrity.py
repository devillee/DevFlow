"""Check the reference pin, native Statechart dependencies and history scoping."""

import json
import re
import runpy
import subprocess
import unittest

from native_plugins import CLAUDE, CODEX, ROOT


class Integrity(unittest.TestCase):
    def test_pinned_reference_snapshot(self):
        def git(*args):
            return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()

        lock = json.loads((ROOT / "upstream/lock.json").read_text())
        pin = lock["pstack"]
        tree = git("rev-parse", f"HEAD:upstream/{pin['path']}")
        self.assertEqual(tree, pin["tree"])
        self.assertEqual(len(git("ls-tree", "-r", tree).splitlines()), pin["files"])
        kit = {}
        for line in git("ls-tree", "-r", "HEAD:upstream/cursor-team-kit").splitlines():
            info, path = line.split("\t")
            kit[path] = info.split()[2]
        self.assertEqual(kit, lock["cursor-team-kit"])

    def test_statechart_dependencies(self):
        for plugin in (CODEX, CLAUDE):
            with self.subTest(plugin=plugin.name):
                scripts = plugin / "skills/statechart/scripts"
                paths = set()
                pending = [scripts / "statechart.ts"]
                while pending:
                    current = pending.pop()
                    if current in paths:
                        continue
                    self.assertTrue(current.is_relative_to(scripts) and current.is_file(), current)
                    paths.add(current)
                    for rel in re.findall(
                        r"""["'](\.{1,2}/[^"']+\.ts|worker\.ts|janitor\.ts|Extract\.lean)["']""",
                        current.read_text(),
                    ):
                        pending.append((current.parent / rel).resolve())
                self.assertEqual(len(paths), 50)
                self.assertEqual(
                    paths | {scripts / "statechart", scripts / "package.json"},
                    {p for p in scripts.rglob("*") if p.is_file()},
                )
                self.assertEqual(
                    json.loads((scripts / "package.json").read_text()), {"type": "module"}
                )


class History(unittest.TestCase):
    def test_paged_transcript_and_scope(self):
        script = CODEX / "skills/mode/scripts/history.py"
        history = runpy.run_path(str(script))["history"]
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
                    "data": [{"cwd": "/repo", "id": "matching", "preview": "private"}],
                    "nextCursor": None,
                }
            self.assertEqual(
                (method, params["threadId"], params["itemsView"]),
                ("thread/turns/list", "matching", "full"),
            )
            if "cursor" in params:
                return {"data": [{"turn": 2}]}
            return {"data": [{"turn": 1}], "nextCursor": "more"}

        with self.assertRaises(ValueError):
            list(history(call, {"/repo"}, True, True, "unrelated"))
        self.assertEqual([name for name, _ in seen], ["thread/list", "thread/list"])
        [meta] = list(history(call, {"/repo"}, True, True))
        self.assertNotIn("preview", meta)
        self.assertEqual(
            list(history(call, {"/repo"}, True, True, "matching")),
            [{"turn": 1}, {"turn": 2}],
        )
