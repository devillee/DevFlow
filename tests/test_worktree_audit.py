"""Run the packaged Git audit against disposable worktrees without a live forge."""

import os
import subprocess
import tempfile
import unittest
from pathlib import Path

from native_plugins import CLAUDE, CODEX


class AuditFixture(unittest.TestCase):
    script = CODEX / "skills/mode/scripts/worktree-audit.sh"

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve()
        self.repo = self.home / "repo"
        self.repo.mkdir()
        self.env = {
            "HOME": str(self.home),
            "PATH": str(self.home) + os.pathsep + os.environ["PATH"],
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_CONFIG_GLOBAL": os.devnull,
            "GIT_ALLOW_PROTOCOL": "file",
            "GIT_TERMINAL_PROMPT": "0",
        }
        for command in ("gh", "origin", "ssh", "curl", "cursor"):
            shim = self.home / command
            shim.write_text('#!/bin/sh\necho "$0 $*" >> "$HOME/unexpected"\nexit 1\n')
            shim.chmod(0o755)
        self.git("init", "-q", "-b", "release")
        self.git("commit", "--allow-empty", "-qm", "base")
        self.wt = self.home / "changes with spaces"
        self.git("worktree", "add", "-q", "-b", "topic", str(self.wt))

    def git(self, *args):
        subprocess.run(
            [
                "git",
                "-c",
                "user.name=Test",
                "-c",
                "user.email=test@example.invalid",
                *args,
            ],
            cwd=self.repo,
            env=self.env,
            check=True,
        )

    def audit(self, base="release", *options):
        result = subprocess.run(
            [self.script, *options, "-b", base, self.repo],
            cwd=self.home,
            env=self.env,
            check=True,
            timeout=10,
            capture_output=True,
            text=True,
        )
        self.assertFalse((self.home / "unexpected").exists())
        _, header, line = result.stdout.splitlines()
        row = dict(zip(header.split("\t"), line.split("\t")))
        self.assertEqual(row["WORKTREE"], str(self.wt))
        self.assertNotIn("PR", row)
        return row


class WorktreeAudit(AuditFixture):
    def test_clean_alone_is_not_clearance(self):
        row = self.audit()
        self.assertEqual((row["MERGED"], row["BUCKET"]), ("YES", "verify-usage"))
        self.git("-C", str(self.wt), "commit", "--allow-empty", "-qm", "pending")
        row = self.audit()
        self.assertEqual((row["MERGED"], row["BUCKET"]), ("no", "review"))

    def test_scratch_and_local_edits_are_preserved(self):
        scratch = self.wt / "not yet committed"
        scratch.write_text("keep")
        self.assertEqual(self.audit()["DIRTY"], "scratch:1")
        self.git("-C", str(self.wt), "add", scratch.name)
        row = self.audit()
        self.assertEqual((row["DIRTY"], row["BUCKET"]), ("wip:1", "hold-wip"))
        self.assertEqual(scratch.read_text(), "keep")

    def test_failed_refresh_does_not_trust_stale_ancestry(self):
        self.git("remote", "add", "origin", str(self.home / "absent.git"))
        self.git("update-ref", "refs/remotes/origin/release", "HEAD")
        row = self.audit("origin/release")
        self.assertEqual((row["MERGED"], row["BUCKET"]), ("unknown", "review"))


class ClaudeWorktreeAudit(WorktreeAudit):
    script = CLAUDE / "skills/mode/scripts/worktree-audit.sh"


class CodexOfflineAudit(AuditFixture):
    def test_offline_skips_configured_forge(self):
        self.git("remote", "add", "origin", "https://example.invalid/demo/repo.git")
        self.git("update-ref", "refs/remotes/origin/release", "HEAD")
        row = self.audit("origin/release", "--offline")
        self.assertEqual((row["MERGED"], row["BUCKET"]), ("unknown", "review"))
