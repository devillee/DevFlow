"""Exercise delivery bindings without credentials or a live forge."""

import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from native_plugins import CODEX


MODE = CODEX / "skills/mode"


class CodexDelivery(unittest.TestCase):
    def test_monitoring_routes(self):
        reference = MODE / "references/monitoring.md"
        self.assertTrue(reference.is_file())
        for playbook in (
            "autonomous-run", "autopilot-full", "babysit", "bug-fix",
            "pause-safely", "shipping", "visual-parity",
        ):
            with self.subTest(playbook=playbook):
                text = (MODE / "playbooks" / f"{playbook}.md").read_text()
                self.assertIn("](../references/monitoring.md)", text)
                self.assertNotIn("/loop", text)

    @unittest.skipUnless(shutil.which("bun") and os.name == "posix", "requires Bun and POSIX")
    def test_watcher_starts_offline_and_checks_once(self):
        with tempfile.TemporaryDirectory(prefix="offline watcher ") as temp:
            work = Path(temp)
            scripts = work / "plugin/scripts"
            shutil.copytree(MODE / "scripts/watch-pr", scripts / "watch-pr")
            watcher = scripts / "watch-pr/watch-pr"
            gh = work / "gh"
            gh.write_text(
                '#!/bin/sh\n'
                'echo "$*" >> calls\n'
                'echo "fixture unavailable" >&2\n'
                'exit 1\n'
            )
            gh.chmod(0o755)
            env = {
                "HOME": temp,
                "PATH": temp + os.pathsep + os.environ["PATH"],
                "BUN_CONFIG_REGISTRY": "http://127.0.0.1:1/",
            }
            result = subprocess.run(
                [watcher, "--owner", "demo", "--repo", "fixture", "--pr", "42",
                 "--status-only", "--max-query-errors", "1"],
                cwd=work, env=env, text=True, capture_output=True, timeout=10,
            )
            self.assertEqual(result.returncode, 7, result.stderr)
            self.assertEqual(json.loads(result.stdout)["kind"], "BLOCKER")
            calls = (work / "calls").read_text().splitlines()
            self.assertEqual(len(calls), 1)
            self.assertTrue(calls[0].startswith("pr view 42 "))
            self.assertFalse((scripts / "node_modules").exists())
