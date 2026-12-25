"""Inspect discovery and explicit skill injection with an empty home and a local, no-model Responses endpoint."""

import concurrent.futures
import contextlib
import http.server
import json
import os
import re
import shlex
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

import yaml

from native_plugins import CODEX, KIT_SKILLS, ROOT

MARKETPLACE = "devflow-codex"
PLUGIN = f"devflow@{MARKETPLACE}"


@contextlib.contextmanager
def installed():
    """Install directly from the repository marketplace in a disposable profile."""
    with tempfile.TemporaryDirectory(prefix="devflow-plugin-") as td:
        home = Path(td).resolve()
        wd = home / "work"
        wd.mkdir()
        config = home / ".codex"
        config.mkdir()
        temp = home / "tmp"
        temp.mkdir()
        env = {
            "HOME": str(home),
            "CODEX_HOME": str(config),
            "PATH": os.environ["PATH"],
            "TMPDIR": str(temp),
            "LANG": "en_US.UTF-8",
            "NO_PROXY": "localhost,127.0.0.1",
            "RUST_LOG": "error",
        }
        manifest = json.loads((CODEX / "plugin.json").read_text())
        version = manifest["version"]

        def plugin(*args):
            result = subprocess.run(
                ["codex", "plugin", *args, "--json"],
                env=env,
                cwd=wd,
                capture_output=True,
                text=True,
                check=False,
                timeout=45,
            )
            if result.returncode:
                raise RuntimeError(result.stderr[-1400:])
            return json.loads(result.stdout)

        plugin("marketplace", "add", str(ROOT))
        info = plugin("add", PLUGIN)
        assert info["version"] == version and info["pluginId"] == PLUGIN, info
        cached = Path(info["installedPath"])
        assert cached.is_relative_to(config)
        status = plugin("list", "--marketplace", MARKETPLACE)["installed"]
        assert len(status) == 1 and status[0]["enabled"], status
        print(f"Installed {PLUGIN} {version} in isolated CODEX_HOME", flush=True)
        yield wd, env, cached
        plugin("remove", PLUGIN)
        assert not plugin("list", "--marketplace", MARKETPLACE)["installed"]
        print("Uninstall confirmed")


def discovery(wd, env, *, all_skills=False):
    msgs = [
        {
            "id": 1,
            "method": "initialize",
            "params": {
                "clientInfo": {
                    "name": "devflow-check",
                    "title": "devflow",
                    "version": "1.0",
                }
            },
        },
        {"method": "initialized", "params": {}},
        {
            "id": 2,
            "method": "skills/list",
            "params": {"cwds": [str(wd)], "forceReload": True},
        },
    ]
    with subprocess.Popen(
        ["codex", "app-server", "--stdio"],
        cwd=wd,
        env=env,
        text=True,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
    ) as p:
        try:
            for msg in msgs:
                print(json.dumps(msg), file=p.stdin, flush=True)
                if "id" not in msg:
                    continue
                for line in p.stdout:
                    res = json.loads(line)
                    if res.get("id") == msg["id"]:
                        break
                else:
                    raise RuntimeError("No response")
                if "error" in res:
                    raise RuntimeError(res["error"])
            data = res["result"]["data"][0]
            rows = data["skills"]
            if not all_skills:
                rows = [x for x in rows if x.get("pluginId") == PLUGIN]
            return rows, data["errors"]
        finally:
            p.terminate()


def capture(wd, env, prompt, reads=(), *, persist=False, run_hooks=False):
    """Use scripted read-only tool calls to verify file delivery, not model reasoning."""
    messages = []

    class Capture(http.server.BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_POST(self):
            payload = self.rfile.read(int(self.headers["Content-Length"]))
            messages.append(json.loads(payload))
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.end_headers()
            events = [
                {
                    "type": "response.created",
                    "response": {"id": "r1", "status": "in_progress"},
                },
                {
                    "type": "response.output_item.done",
                    "output_index": 0,
                    "item": {
                        "type": "message",
                        "role": "assistant",
                        "id": "m1",
                        "content": [{"type": "output_text", "text": "received"}],
                    },
                },
                {
                    "type": "response.completed",
                    "response": {"id": "r1", "status": "completed", "output": []},
                },
            ]
            round_no = len(messages)
            for idx in (0, 2):
                events[idx]["response"]["id"] = f"r{round_no}"
            if round_no <= len(reads):
                command = "cat " + shlex.quote(str(reads[round_no - 1]))
                events[1]["item"] = {
                    "type": "function_call",
                    "name": "exec_command",
                    "id": f"file_{round_no}",
                    "call_id": f"read_{round_no}",
                    "arguments": json.dumps(
                        {"cmd": command, "max_output_tokens": 12000}
                    ),
                }
            for event in events:
                self.wfile.write(
                    (
                        "event: "
                        + event["type"]
                        + "\ndata: "
                        + json.dumps(event)
                        + "\n\n"
                    ).encode()
                )

    with http.server.HTTPServer(("127.0.0.1", 0), Capture) as server:
        threading.Thread(
            target=server.serve_forever, kwargs={"poll_interval": 0.04}, daemon=True
        ).start()
        cfg = {
            "model_provider": "localcheck",
            "model_providers.localcheck": {
                "name": "localcheck",
                "base_url": f"http://127.0.0.1:{server.server_port}/v1",
                "wire_api": "responses",
                "request_max_retries": 0,
                "stream_max_retries": 0,
            },
        }
        args = [
            "codex",
            "exec",
            "--skip-git-repo-check",
            "--sandbox",
            "read-only",
            "--color",
            "never",
        ]
        if not persist:
            args.append("--ephemeral")
        if run_hooks:
            # Run the checked-in hook in the isolated test profile.
            args.append("--dangerously-bypass-hook-trust")
        args += ["-c", 'model_provider="localcheck"']
        for k, v in cfg["model_providers.localcheck"].items():
            args += ["-c", "model_providers.localcheck." + k + "=" + json.dumps(v)]
        try:
            p = subprocess.run(
                args + [prompt],
                cwd=wd,
                env=env,
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                timeout=25,
                check=False,
            )
        finally:
            server.shutdown()
    if not messages or p.returncode != 0:
        raise RuntimeError((p.returncode, p.stderr[-1200:]))
    assert len(messages) == len(reads) + 1, (prompt, len(messages))
    for number, file in enumerate(reads, 1):
        receipts = [
            item["output"]
            for item in messages[number]["input"]
            if item.get("type") == "function_call_output"
            and item.get("call_id") == f"read_{number}"
        ]
        assert len(receipts) == 1, (file.name, receipts)
        assert file.read_text().strip() in receipts[0], (file.name, receipts[0][-1000:])
    return "\n".join(
        c.get("text", "")
        for x in messages[0]["input"]
        for c in x.get("content", [])
        if isinstance(c, dict)
    )


def check_authored_skills(wd, env, cached):
    project = wd / "skill project"
    project.mkdir()
    creator = (cached / "skills/create-verification-skill/SKILL.md").read_text()
    mode = (cached / "skills/automate-me/SKILL.md").read_text()
    verify = re.search(r"`([.a-z/-]+verify-<app>/SKILL\.md)`", creator)[1]
    personal = re.search(r"`([.a-z/-]+<handle>/<handle>-mode/SKILL\.md)`", mode)[1]
    skills = {
        "verify-sprig": project / verify.replace("<app>", "sprig"),
        "mei-mode": project / personal.replace("<handle>", "mei"),
    }
    for name, path in skills.items():
        path.parent.mkdir(parents=True)
        path.write_text(
            f"---\nname: {name}\ndescription: Exercise {name} for this project.\n---\n"
            f"Return the fixture marker for {name}.\n"
        )
    policy = skills["mei-mode"].parent / "agents/openai.yaml"
    policy.parent.mkdir()
    policy.write_text("policy:\n  allow_implicit_invocation: false\n")
    rows, errors = discovery(project, env, all_skills=True)
    assert not errors, errors
    found = {row["name"]: Path(row["path"]) for row in rows if row["enabled"]}
    ordinary = capture(project, env, "Describe this project.")
    assert "- verify-sprig:" in ordinary and "- mei-mode:" not in ordinary
    for name, path in skills.items():
        assert found.get(name) == path, name
        body = capture(project, env, f"${name} Inspect this.")
        assert path.read_text().strip() in body, name
    print("Project skill discovery, explicit invocation and mode policy checked", flush=True)


def check_history(wd, env, cached):
    # Both sessions are real Codex recordings with synthetic content in the scratch HOME.
    other = wd / "another folder"
    other.mkdir()
    note = other / "fixture.txt"
    note.write_text("Scoped command evidence.")
    capture(other, env, "Isolated sibling marker.", [note], persist=True)
    note.unlink()

    def read(folder, *extra, code=0):
        reply = subprocess.run(
            [
                sys.executable,
                "-B",
                str(cached / "skills/mode/scripts/history.py"),
                "--cwd",
                str(folder),
                *extra,
            ],
            env=env,
            cwd=wd,
            timeout=25,
            text=True,
            capture_output=True,
            check=False,
        )
        assert reply.returncode == code, reply.stderr[-300:]
        return [json.loads(line) for line in reply.stdout.splitlines()]

    for options in ((), ("--local-index",)):
        [first] = read(wd, *options)
        [second] = read(other, *options)
        assert first["cwd"] == str(wd) and second["cwd"] == str(other)
        assert first["id"] != second["id"] and "preview" not in first
        turns = read(wd, *options, "--id", first["id"])
        assert "Describe this project." in str(turns) and "sibling marker" not in str(turns)
        assert read(wd, *options, "--id", second["id"], code=1) == []
        evidence = read(other, *options, "--id", second["id"])
        assert "Scoped command evidence." in str(evidence)
    print(
        "History read matched the selected workspace. Cross-workspace read rejected.",
        flush=True,
    )


def check_entry(wd, env, cached, name):
    path = cached / "skills" / name.split(":")[1] / "SKILL.md"
    entry = path.read_text().strip()
    reads = []
    instructions = path.parent / "instructions.md"
    if instructions.is_file():
        assert "](./instructions.md)" in entry, name
        reads.append(instructions)
    if name in {"devflow:setup", "devflow:mode", "devflow:arena", "devflow:swarm", "devflow:interrogate"}:
        reads.append(cached / "skills/mode/references/models.md")
    if name in {"devflow:swarm", "devflow:arena", "devflow:maintain-verification-skill"}:
        reads.append(cached / "skills/mode/references/isolation.md")
    if name == "devflow:mode":
        reads.extend([path.parent / "worker.md", cached / "agents/playbook-worker.md"])
    if name in {"devflow:setup", "devflow:arena", "devflow:no-prose", "devflow:show-me-your-work"}:
        reads.append(cached / "skills/mode/references/external-review.md")
    if name in {"devflow:mode", "devflow:help", "devflow:setup", "devflow:automate-me"}:
        reads.append(cached / "skills/mode/references/user-input.md")
    if name == "devflow:no-comments":
        reads.append(cached / "agents/comment-sicko.md")
    body = capture(wd, env, "$" + name + " Inspect this.", reads)
    assert f"<name>{name}</name>" in body and f"<path>{path}</path>" in body, name
    assert entry in body, name
    assert set(re.findall(r"<name>(devflow:[^<]+)</name>", body)) == {name}, name


def main():
    with installed() as (wd, env, cached):
        rows, errors = discovery(wd, env)
        assert not errors, errors
        expected = {
            "devflow:" + s.parent.name for s in CODEX.glob("skills/*/SKILL.md")
        }
        names = {x["name"] for x in rows if x["enabled"]}
        assert (
            len(names) == 62
            and names == expected
            and "devflow:make-bot-ui" not in names
        ), (
            len(names),
            expected - names,
            names - expected,
        )
        for row in rows:
            path = cached / "skills" / row["name"].split(":")[1] / "SKILL.md"
            assert Path(row["path"]) == path, row
            metadata = CODEX / "skills" / path.parent.name / "agents/openai.yaml"
            interface = yaml.safe_load(metadata.read_text())["interface"]
            assert row["interface"]["displayName"] == interface["display_name"], row
            assert (
                row["interface"]["shortDescription"] == interface["short_description"]
            ), row

        def inventory(root):
            return {p.relative_to(root) for p in root.rglob("*") if p.is_file()}

        files = inventory(CODEX)
        assert files == inventory(cached), files ^ inventory(cached)
        for rel in files:
            path, loaded = CODEX / rel, cached / rel
            assert loaded.read_bytes() == path.read_bytes(), path
            assert (loaded.stat().st_mode & 0o111) == (path.stat().st_mode & 0o111), (
                path
            )
        print(
            f"{len(names)} enabled skills, localized labels, and supporting files checked",
            flush=True,
        )
        control = capture(wd, env, "Describe this project.", persist=True)
        listed = set(re.findall(r"^- (devflow:[a-z0-9-]+):", control, re.MULTILINE))
        implicit = {"devflow:setup"} | {f"devflow:{name}" for name in KIT_SKILLS}
        assert listed == implicit and "<name>devflow:" not in control, listed
        print("Implicit setup and cursor-team-kit skills checked", flush=True)
        if "--entries-only" in sys.argv:
            with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
                checks = [pool.submit(check_entry, wd, env, cached, name) for name in sorted(names)]
                for check in checks:
                    check.result()
            print(f"{len(names)} complete skill entries and scripted instruction reads checked")
            return

        check_history(wd, env, cached)
        check_authored_skills(wd, env, cached)

        routing = (cached / "hooks/mode-routing.md").read_text().strip()
        mode = cached / "skills/mode/SKILL.md"
        setting = Path(env["CODEX_HOME"]) / "devflow-mode"
        prompt = "Investigate why the import drops its final record."
        assert routing not in control
        for value in (None, "off", "on"):
            if value is not None:
                setting.write_text(value + "\n")
            body = capture(wd, env, prompt, run_hooks=True)
            assert (routing in body) == (value != "off"), value
            assert (str(mode) in body) == (value != "off"), value
            assert "<name>devflow:mode</name>" not in body, value
        setting.write_text("off\n")
        print("SessionStart routing checked with the default, Off, and On", flush=True)

        def check(name):
            path = cached / "skills" / name.split(":")[1] / "SKILL.md"
            reads = []
            if (path.parent / "instructions.md").exists():
                for ref in re.findall(r"\]\(([^)]+)\)", path.read_text()):
                    dependency = (path.parent / ref.partition("#")[0]).resolve()
                    assert dependency.is_relative_to(cached)
                    if dependency not in reads:
                        reads.append(dependency)
                assert path.parent / "instructions.md" in reads
            if name in {"devflow:recall", "devflow:automate-me", "devflow:show-me-your-work", "devflow:no-prose"}:
                assert "](../mode/references/history.md)" in path.read_text()
                reads.append(cached / "skills/mode/references/history.md")
            if name == "devflow:help":
                reads.extend(
                    [
                        path.parent / "references/prompting.md",
                        path.parent / "references/recipes.md",
                        cached / "skills/mode/playbooks/opening-a-pr.md",
                    ]
                )
            if name == "devflow:mode":
                reads.extend(
                    [
                        path.parent / "playbooks/bug-fix.md",
                        path.parent / "playbooks/opening-a-pr.md",
                        cached / "skills/architect/SKILL.md",
                        cached / "skills/no-comments/SKILL.md",
                        path.parent / "worker.md",
                        cached / "agents/playbook-worker.md",
                        cached / "agents/comment-sicko.md",
                        *(cached / "skills" / tool / "SKILL.md" for tool in KIT_SKILLS),
                    ]
                )
            body = capture(wd, env, "$" + name + " Inspect this.", reads)
            assert (
                "<name>" + name + "</name>" in body
                and "<path>" + str(path) + "</path>" in body
            ), name
            assert path.read_text().strip() in body, name
            assert not any(
                "<name>" + other + "</name>" in body for other in expected - {name}
            ), name

        subset = ["devflow:mode", "devflow:help", "devflow:setup", "devflow:statechart"]
        subset.extend(f"devflow:{name}" for name in sorted(KIT_SKILLS))
        if "--all" in sys.argv:
            subset = sorted(names)
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
            for i, _ in enumerate(pool.map(check, subset), 1):
                if i % 10 == 0 or i == len(subset):
                    print(f"Explicit entries {i}/{len(subset)}", flush=True)
        print("All four long skills reached their full text via scripted tool reads.")


if __name__ == "__main__":
    main()
