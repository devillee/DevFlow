"""Read workspace-scoped history from the Codex App Server. No session is resumed."""

import argparse
import json
import subprocess
import sys
from contextlib import contextmanager
from pathlib import Path

CHATS = ["cli", "vscode", "exec", "appServer"]
CHILDREN = [
    "subAgent",
    "subAgentReview",
    "subAgentCompact",
    "subAgentThreadSpawn",
    "subAgentOther",
]


@contextmanager
def server():
    with subprocess.Popen(
        ["codex", "app-server", "--stdio"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        text=True,
        encoding="utf-8",
    ) as process:
        counter = 0

        def send(method, params, notify=False):
            nonlocal counter
            counter += 1
            msg = {"method": method, "params": params}
            if not notify:
                msg["id"] = counter
            print(json.dumps(msg), file=process.stdin, flush=True)
            if notify:
                return
            for line in process.stdout:
                reply = json.loads(line)
                if reply.get("id") != counter:
                    continue
                if "error" in reply:
                    raise RuntimeError(reply["error"]["message"])
                return reply["result"]
            raise RuntimeError("Codex App Server exited without returning history")

        try:
            send(
                "initialize",
                {
                    "clientInfo": {
                        "name": "devflow-history",
                        "title": "devflow",
                        "version": "1",
                    }
                },
            )
            send("initialized", {}, notify=True)
            yield send
        finally:
            process.terminate()


def pages(call, method, params):
    while True:
        reply = call(method, params)
        yield from reply["data"]
        if not reply.get("nextCursor"):
            break
        params = {**params, "cursor": reply["nextCursor"]}


def sessions(call, roots, children=False, archived=False):
    params = {
        "cwd": sorted(roots),
        "modelProviders": [],
        "sortKey": "updated_at",
        "sortDirection": "desc",
        "useStateDbOnly": True,
        "sourceKinds": CHATS + (CHILDREN if children else []),
        "archived": archived,
    }
    for row in pages(call, "thread/list", params):
        if row.get("cwd") in roots:
            # No previews or user messages until a scoped thread is selected.
            yield {
                key: row.get(key)
                for key in ("id", "cwd", "updatedAt", "source", "status")
            }


def history(call, roots, children=False, archived=False, thread=None):
    rows = sessions(call, roots, children, archived)
    if thread is None:
        yield from rows
        return
    if not any(row["id"] == thread for row in rows):
        raise ValueError(
            "Thread not found in the selected directories and session kinds"
        )
    yield from pages(
        call,
        "thread/turns/list",
        {"threadId": thread, "sortDirection": "asc", "itemsView": "full"},
    )


def worktrees(cwd):
    data = subprocess.check_output(
        ["git", "-C", cwd, "worktree", "list", "--porcelain", "-z"], text=True
    )
    return {
        str(Path(s[9:]).resolve())
        for s in data.split("\0")
        if s.startswith("worktree ")
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--cwd", type=Path, required=True, help="exact working directory"
    )
    parser.add_argument("--include-subagents", action="store_true")
    parser.add_argument("--archived", action="store_true")
    cmd = parser.add_mutually_exclusive_group()
    cmd.add_argument("--id", help="read turns only for a matching thread")
    cmd.add_argument(
        "--worktrees",
        action="store_true",
        help="list metadata for this repository's worktree roots",
    )
    args = parser.parse_args()
    roots = worktrees(args.cwd) if args.worktrees else {str(args.cwd.resolve())}
    with server() as call:
        for row in history(call, roots, args.include_subagents, args.archived, args.id):
            print(json.dumps(row, ensure_ascii=False))


if __name__ == "__main__":
    try:
        main()
    except (
        OSError,
        KeyError,
        RuntimeError,
        ValueError,
        subprocess.CalledProcessError,
    ) as exc:
        sys.exit(f"devflow history unavailable: {exc}")
