"""Exercise the Codex CLI example and verify installed runtime bindings."""

import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from native_plugins import CODEX


SKILLS = CODEX / "skills"


@unittest.skipUnless(os.name == "posix", "The PTY example requires a POSIX terminal")
class TerminalHarness(unittest.TestCase):
    def run_example(self, reply):
        skill = (SKILLS / "control-cli/SKILL.md").read_text()
        example = skill.split("## Minimal PTY Harness", 1)[1].split("```python\n", 1)[1].split("```", 1)[0]
        example = example.replace('"<command>", "<arg>"', 'sys.executable, "-B", "demo.py"')
        example = example.replace("<ready text>", "ready>").replace("<help response>", "commands: quit")
        with tempfile.TemporaryDirectory(prefix="devflow cli ") as folder:
            (Path(folder) / "demo.py").write_text(
                'if input("ready> ") == "help":\n'
                f'    print({reply!r}, flush=True)\n'
            )
            return subprocess.run(
                [sys.executable, "-B", "-c", "import sys\n" + example],
                cwd=folder,
                text=True,
                capture_output=True,
                timeout=8,
            )

    def test_reads_response_after_prompt(self):
        result = self.run_example("commands: quit")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertLess(result.stdout.index("ready>"), result.stdout.index("commands: quit"))

    def test_echo_without_expected_reply_is_not_success(self):
        result = self.run_example("unknown command")
        self.assertNotEqual(result.returncode, 0)


class RuntimeBindings(unittest.TestCase):
    def test_bundled_drivers(self):
        for source, names in (
            ("mode/SKILL.md", ("control-ui", "control-cli", "deslop")),
            ("mode/playbooks/autopilot-full.md", ("control-ui", "control-cli", "deslop")),
            ("mode/playbooks/opening-a-pr.md", ("deslop",)),
            ("mode/playbooks/shipping.md", ("control-ui", "control-cli")),
            ("help/instructions.md", ("control-ui", "control-cli", "deslop")),
        ):
            with self.subTest(source=source):
                path = SKILLS / source
                text = path.read_text()
                self.assertNotIn("cursor-team-kit", text)
                links = re.findall(r"\]\(([^)]+/SKILL\.md)\)", text)
                targets = {(path.parent / ref).resolve() for ref in links}
                for name in names:
                    self.assertIn(SKILLS / name / "SKILL.md", targets)
