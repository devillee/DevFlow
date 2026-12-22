import json
import os
import subprocess
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from native_plugins import CLAUDE, CODEX

TOKEN = "fake-secret-header"
FIRST = {"model": "pool/judge:latest", "vendor": "anthropic"}
SECOND = {"model": "alternative", "vendor": "google"}


def completion(model, text="OK", finish="stop"):
    choice = {"message": {"role": "assistant", "content": text}, "finish_reason": finish}
    return {"model": model, "choices": [choice]}


def batch(workflow="arena", vendors=("openai",), prompts=("Compare A and B",)):
    return {"workflow": workflow, "source_vendors": vendors, "prompts": prompts}


class Gateway(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        self.server.calls.append(
            (
                self.command,
                self.path,
                self.headers.get("Authorization"),
                json.loads(body) if body else None,
            )
        )
        reply = self.server.replies.pop(0) if self.server.replies else (500, None)
        status, data = reply if isinstance(reply, tuple) else (200, reply)
        self.send_response(status)
        if 300 <= status < 400:
            self.send_header("Location", "/wrong-target")
        self.end_headers()
        self.wfile.write(data if isinstance(data, bytes) else json.dumps(data).encode())

    do_POST = do_GET


class ExternalReview(unittest.TestCase):
    script = CODEX / "skills/mode/scripts/external_review.py"

    @classmethod
    def setUpClass(cls):
        cls.server = HTTPServer(("127.0.0.1", 0), Gateway)
        cls.addClassCleanup(cls.server.server_close)
        worker = threading.Thread(target=cls.server.serve_forever, daemon=True)
        worker.start()
        cls.addClassCleanup(worker.join)
        cls.addClassCleanup(cls.server.shutdown)

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        self.file = self.home / "config space" / "external-review.json"
        self.env = {
            "PATH": os.environ["PATH"],
            "HOME": str(self.home),
            "USERPROFILE": str(self.home),
            "DEVFLOW_CONFIG_DIR": str(self.file.parent),
            "REVIEW_KEY": TOKEN,
            "OPENAI_API_KEY": "unrelated-host-key",
        }
        self.calls = self.server.calls = []
        self.replies = self.server.replies = []
        self.base = f"http://127.0.0.1:{self.server.server_port}"
        self.gateway = {"base_url": self.base + "/tenant/test/v2/", "api_key_env": "REVIEW_KEY"}
        self.config = {"enabled": True, "gateway": self.gateway, "reviewers": [FIRST]}

    def cli(self, command, data=None, status="ok"):
        raw = data if isinstance(data, bytes) else json.dumps(data, ensure_ascii=False).encode()
        process = subprocess.run(
            [sys.executable, self.script, command],
            check=False,
            input=raw,
            env=self.env,
            capture_output=True,
            timeout=10,
        )
        self.assertEqual(process.stderr, b"")
        self.assertNotIn(TOKEN.encode(), process.stdout)
        self.assertEqual(len(process.stdout.splitlines()), 1)
        result = json.loads(process.stdout)
        self.assertEqual(result["status"], status, result)
        self.assertEqual(process.returncode, int(status in ("unavailable", "error")))
        return result

    def test_setup_discovery_probe_save_edit_and_disable(self):
        self.assertEqual(self.cli("status", status="disabled")["path"], str(self.file))
        self.cli("review", batch(), "disabled")
        self.assertFalse(self.file.exists())
        self.assertFalse(self.calls)
        self.config["reviewers"].append(SECOND)
        self.replies.extend(
            [
                {"data": [{"id": FIRST["model"]}, {"id": "alternative"}]},
                completion("version-23"),
                completion("alternative"),
            ]
        )
        models = self.cli("models", self.gateway)
        self.assertEqual(models["models"], ["pool/judge:latest", "alternative"])
        proposed = self.cli("probe", self.config)["config"]
        self.assertEqual(proposed["reviewers"], [dict(FIRST, response_model="version-23"), SECOND])
        self.assertFalse(self.file.exists())
        self.assertEqual(self.calls[0], ("GET", "/tenant/test/v2/models", "Bearer " + TOKEN, None))
        for (method, path, auth, body), model in zip(self.calls[1:], models["models"]):
            self.assertEqual(
                (method, path, auth),
                ("POST", "/tenant/test/v2/chat/completions", "Bearer " + TOKEN),
            )
            self.assertEqual(body["model"], model)
            self.assertFalse(body["stream"])
            self.assertEqual(len(body["messages"]), 1)
            self.assertEqual(len(body["messages"][0]["content"].splitlines()), 1)
        self.assertEqual(self.cli("save", proposed)["path"], str(self.file))
        self.assertEqual(json.loads(self.file.read_bytes()), proposed)
        if os.name != "nt":
            self.assertEqual(self.file.stat().st_mode & 0o077, 0)
        self.env["CODEX_HOME"] = str(self.home / "host-a")
        self.env["CLAUDE_CONFIG_DIR"] = str(self.home / "host-b")
        self.assertEqual(self.cli("status", status="ready")["config"], proposed)
        self.assertEqual(len(self.calls), 3)
        self.replies.append(completion("version-23", "判断结果"))
        result = self.cli("review", batch(prompts=["匿名评分"]))
        self.assertEqual(result["answers"], ["判断结果"])
        self.assertEqual(result["model"], "version-23")
        self.assertEqual(result["requested_model"], FIRST["model"])
        self.assertEqual(self.calls[-1][3]["messages"], [{"role": "user", "content": "匿名评分"}])

        self.cli("save", dict(self.config, gateway={"base_url": self.base}, reviewers=[SECOND]))
        self.replies.append(completion("alternative"))
        self.cli("review", batch())
        self.assertEqual(self.calls[-1][:3], ("POST", "/chat/completions", None))
        self.cli("save", {"enabled": False})
        self.assertEqual(self.cli("status", status="disabled")["config"]["reviewers"], [SECOND])
        self.cli("review", batch(), "disabled")
        self.assertEqual(len(self.calls), 5)

    def test_default_and_xdg_locations(self):
        del self.env["DEVFLOW_CONFIG_DIR"]
        path = self.home / ".config/devflow/external-review.json"
        self.assertEqual(self.cli("status", status="disabled")["path"], str(path))
        self.env["XDG_CONFIG_HOME"] = str(self.home / "xdg")
        self.assertEqual(
            self.cli("save", self.config)["path"],
            str(self.home / "xdg/devflow/external-review.json"),
        )

    def test_only_eligible_reviewers_in_order_and_same_model_for_all_pairs(self):
        same = {"model": "same", "vendor": "openai"}
        self.cli("save", dict(self.config, reviewers=[same, FIRST, SECOND]))
        self.replies.append((503, "down"))
        self.replies.extend(completion("alternative", answer) for answer in ("A", "B", "D", "C"))
        prompts = ["A B", "B A", "C D", "D C"]
        result = self.cli("review", batch("no-prose", prompts=prompts))
        self.assertEqual(result["attempted"], [FIRST["model"], "alternative"])
        self.assertEqual(result["answers"], ["A", "B", "D", "C"])
        self.assertEqual(result["vendor"], "google")
        self.assertIs(result["vendor_verified"], True)
        bodies = [entry[3] for entry in self.calls]
        self.assertEqual([body["model"] for body in bodies], [FIRST["model"]] + ["alternative"] * 4)
        self.assertEqual([body["messages"][0]["content"] for body in bodies], ["A B"] + prompts)
        blocked = batch("eval", ["anthropic", "openai", "google"])
        self.assertEqual(self.cli("review", blocked, "unavailable")["attempted"], [])
        self.assertEqual(len(self.calls), 5)

    def test_second_pass_failure_rejects_pair_without_substitution(self):
        self.cli("save", dict(self.config, reviewers=[FIRST, SECOND]))
        self.replies.extend([completion(FIRST["model"], "A"), completion("unexpected")])
        result = self.cli("review", batch("no-prose", prompts=["A B", "B A"]), "unavailable")
        self.assertEqual(result["attempted"], [FIRST["model"]])
        self.assertIs(result["incomplete"], True)
        self.assertNotIn("answers", result)
        self.assertEqual(len(self.calls), 2)

    def test_unknown_vendor_is_only_permitted_for_optional_comparisons(self):
        self.cli("save", self.config)
        for workflow in ("show-me-your-work", "no-prose"):
            self.cli("review", batch(workflow, []), "unavailable")
            self.cli("review", batch(workflow, ["anthropic"]), "unavailable")
            self.cli("review", batch(workflow, ["unknown"]), "error")
        self.assertFalse(self.calls)
        for workflow in ("arena", "eval"):
            self.replies.append(completion(FIRST["model"]))
            self.assertIs(self.cli("review", batch(workflow, []))["vendor_verified"], False)
        self.replies.append(completion(FIRST["model"]))
        self.assertIs(self.cli("review", batch("show-me-your-work"))["vendor_verified"], True)

    def test_only_confirmed_response_model_after_alias_probe(self):
        pinned = dict(self.config, reviewers=[dict(FIRST, response_model="version-1")])
        self.cli("save", pinned)
        self.replies.extend([completion("version-2"), completion(FIRST["model"])])
        self.cli("probe", pinned, "unavailable")
        self.cli("review", batch(), "unavailable")
        self.assertEqual(self.cli("status", status="ready")["config"], pinned)

    def test_malformed_gateway_output_is_not_a_verdict(self):
        self.cli("save", self.config)
        for data in (
            b"not JSON",
            {},
            {"choices": []},
            {"model": FIRST["model"], "choices": None},
            completion(""),
            completion("unexpected"),
            completion(FIRST["model"], "   "),
            completion(FIRST["model"], None),
            completion(FIRST["model"], finish="length"),
            completion(FIRST["model"], TOKEN),
        ):
            with self.subTest(data=data):
                self.replies.append(data)
                failure = self.cli("review", batch(), "unavailable")
                self.assertEqual(failure["attempted"], [FIRST["model"]])
                self.assertNotIn("answers", failure)
        self.replies.append({"data": [{"id": None}]})
        self.cli("models", self.gateway, "unavailable")

    def test_no_redirects_or_leaks_from_errors_or_missing_credentials(self):
        self.cli("save", self.config)
        self.replies.extend([(302, TOKEN), (307, TOKEN), (401, TOKEN)])
        self.cli("models", self.gateway, "unavailable")
        self.cli("review", batch(), "unavailable")
        auth = self.cli("review", batch(), "unavailable")
        self.assertIn("401", auth["reason"])
        del self.env["REVIEW_KEY"]
        self.cli("models", self.gateway, "unavailable")
        self.cli("review", batch(), "unavailable")
        self.assertEqual([call[0] for call in self.calls], ["GET", "POST", "POST"])
        self.assertTrue(all(call[1].startswith("/tenant/test/v2/") for call in self.calls))

    def test_invalid_settings_and_review_requests_do_not_write_or_send(self):
        self.cli("save", self.config)
        bad_gateways = [
            {"base_url": "https://user:" + TOKEN + "@host/v1"},
            {"base_url": self.base + "?" + TOKEN},
            {"base_url": self.base + "#" + TOKEN},
            {"base_url": "file:///tmp"},
            dict(self.gateway, api_key=TOKEN),
            dict(self.gateway, api_key_env="BAD-NAME"),
        ]
        for gateway in bad_gateways:
            self.cli("save", dict(self.config, gateway=gateway), "error")
        for data in (
            b"\xff",
            b"[]",
            dict(self.config, enabled=1),
            dict(self.config, reviewers=[]),
            dict(self.config, reviewers=[FIRST, FIRST]),
            dict(self.config, reviewers=[dict(FIRST, vendor="")]),
        ):
            self.cli("save", data, "error")
        self.assertEqual(json.loads(self.file.read_bytes()), self.config)
        for data in (
            batch("other"),
            batch(prompts=[]),
            batch(prompts=[" "]),
            batch(prompts=["a", "", "c"]),
        ):
            self.cli("review", data, "error")
        self.file.write_text('{"api_key":"' + TOKEN + '"}')
        self.cli("status", status="error")
        self.cli("review", batch(), "error")
        self.assertFalse(self.calls)


class ClaudeExternalReview(ExternalReview):
    script = CLAUDE / "skills/mode/scripts/external_review.py"
