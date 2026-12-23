"""Check the Codex question routes against the upstream choices."""

import re
import unittest

from native_plugins import CODEX, ROOT


SKILLS = CODEX / "skills"
UPSTREAM = ROOT / "upstream/pstack/skills"


def first_choices(text, heading):
    section = text.split(heading, 1)[1]
    choices = section[section.index("\n- ") + 1:].split("\n\n", 1)[0]
    return re.findall(r"^- (.+)$", choices, re.MULTILINE)


class CodexInteraction(unittest.TestCase):
    def test_options_and_order(self):
        cases = (
            ("poteto-help", "help/instructions.md", "## Find out what they need", 5),
            ("setup-pstack", "setup/instructions.md", "**(a) Ask for a budget.**", 3),
            ("automate-me", "automate-me/SKILL.md", "## 0. Check for an existing skill", 2),
        )
        for source, path, heading, count in cases:
            with self.subTest(skill=source):
                original = (UPSTREAM / source / "SKILL.md").read_text()
                expected = first_choices(original.replace("/poteto-mode", "$devflow:mode"), heading)
                self.assertEqual(len(expected), count)
                current = (SKILLS / path).read_text()
                self.assertEqual(first_choices(current, heading), expected)
                self.assertIn("](../mode/references/user-input.md)", current)

    def test_no_cursor_question_calls(self):
        for path in SKILLS.rglob("*.md"):
            self.assertNotRegex(path.read_text(), r"\bAskQuestion\b|allow_multiple:", path)
