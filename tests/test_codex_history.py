"""Exercise the scoped local history reader with synthetic data."""

import json
import runpy
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from native_plugins import CODEX


reader = runpy.run_path(str(CODEX / "skills/mode/scripts/history.py"))


class LocalHistory(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name).resolve()
        self.root = str(self.home / "project")
        self.record = self.home / "sessions" / "rollout-one.jsonl"
        self.record.parent.mkdir()
        child = json.dumps(
            {"subagent": {"thread_spawn": {"parent_thread_id": "one", "depth": 1}}}
        )
        with closing(sqlite3.connect(self.home / "state_5.sqlite")) as db:
            db.execute("CREATE TABLE threads (id, cwd, updated_at, source, rollout_path, archived)")
            db.executemany(
                "INSERT INTO threads VALUES (?, ?, ?, ?, ?, ?)",
                [
                    ("one", self.root, 1, "exec", str(self.record), 0),
                    ("other", self.root + "-extra", 5, "cli", "not-in-scope", 0),
                    ("archived", self.root, 4, "exec", "archived", 1),
                    ("worker", self.root, 3, child, "child", 0),
                ],
            )
            db.commit()

    def history(self, **options):
        return list(reader["local_history"](self.home, {self.root}, **options))

    def test_index_filters_before_reading_content(self):
        self.assertEqual([row["id"] for row in self.history()], ["one"])
        self.assertEqual([row["id"] for row in self.history(children=True)], ["worker", "one"])
        self.assertEqual([row["id"] for row in self.history(archived=True)], ["archived"])
        for thread in ("other", "worker", "archived"):
            with self.assertRaises(ValueError):
                self.history(thread=thread)

    def test_recording_identity_and_completed_events(self):
        def event(thread, kind):
            return {
                "type": "event_msg",
                "payload": {
                    "type": "item_completed", "thread_id": thread, "turn_id": "turn",
                    "item": {"type": kind},
                },
            }

        header = {"type": "session_meta", "payload": {"id": "one", "cwd": self.root}}
        rows = [
            header,
            event("one", "CommandExecution"),
            event("other", "UserMessage"),
            event("one", "Reasoning"),
        ]
        self.record.write_text("\n".join(map(json.dumps, rows)))
        self.assertEqual(
            self.history(thread="one"),
            [{"id": "turn", "items": [{"type": "CommandExecution"}]}],
        )
        for field in ("id", "cwd"):
            with self.subTest(field=field):
                original = header["payload"][field]
                header["payload"][field] = "elsewhere"
                self.record.write_text("\n".join(map(json.dumps, rows)))
                with self.assertRaises(ValueError):
                    self.history(thread="one")
                header["payload"][field] = original

    def test_recording_outside_profile_is_rejected(self):
        outside = self.home / self.record.name
        outside.write_text("not a session")
        self.record.symlink_to(outside)
        with self.assertRaisesRegex(ValueError, "outside"):
            self.history(thread="one")
