"""Paths used by the native plugin tests."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CODEX = ROOT / "plugins/devflow-codex"
CLAUDE = ROOT / "plugins/devflow-claude"
KIT_SKILLS = {"deslop", "control-cli", "control-ui"}
