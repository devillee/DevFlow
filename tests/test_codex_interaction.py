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

    def test_chat_question_routes(self):
        guide = SKILLS / "mode/references/user-input.md"
        for source in (
            "mode/instructions.md",
            "setup/SKILL.md",
            "help/instructions.md",
            "automate-me/SKILL.md",
        ):
            with self.subTest(source=source):
                path = SKILLS / source
                links = re.findall(r"\]\(([^)]+user-input\.md)\)", path.read_text())
                self.assertIn(guide, {(path.parent / link).resolve() for link in links})

    def test_no_question_tools(self):
        for path in SKILLS.rglob("*.md"):
            self.assertNotRegex(
                path.read_text(),
                r"\b(?:AskQuestion|AskUserQuestion|request_user_input(?:_async)?)\b|allow_multiple:",
                path,
            )
