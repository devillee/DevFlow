"""Read workspace-scoped history from Codex. No session is resumed."""

import argparse
import json
import os
import sqlite3
import subprocess
import sys
from contextlib import closing, contextmanager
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
    for turn in pages(
        call,
        "thread/turns/list",
        {"threadId": thread, "sortDirection": "asc", "itemsView": "full"},
    ):
        if "items" in turn:
            turn = dict(turn)
            turn["items"] = [
                item for item in turn["items"] if item.get("type") != "reasoning"
            ]
        yield turn


def recorded_items(path, root, thread):
    """Expose completed conversation events only, never internal model records."""
    found = False
    with path.open(encoding="utf-8") as stream:
        header = json.loads(stream.readline())
        meta = header["payload"]
        if (
            header["type"] != "session_meta"
            or meta["id"] != thread
            or meta["cwd"] != root
        ):
            raise ValueError("Recording does not match the requested thread and directory")
        for line in stream:
            record = json.loads(line)
            if record["type"] != "event_msg":
                continue
            event = record["payload"]
            if event.get("type") != "item_completed" or event.get("thread_id") != thread:
                continue
            item = event["item"]
            if item["type"] not in (
                "UserMessage", "AgentMessage", "CommandExecution", "FileChange",
                "McpToolCall", "CollabAgentToolCall", "DynamicToolCall",
            ):
                continue
            found = True
            yield {"id": event["turn_id"], "items": [item]}
    if not found:
        raise ValueError("No supported completed events in this recording")


def local_history(home, roots, children=False, archived=False, thread=None):
    """Read the local index in read-only mode when the App Server cannot start."""
    db = home / "state_5.sqlite"
    placeholders = ",".join("?" for _ in roots)
    query = (
        "SELECT id, cwd, updated_at, source, rollout_path FROM threads "
        f"WHERE cwd IN ({placeholders}) AND archived = ?"
    )
    params = [*roots, int(archived)]
    if thread is not None:
        query += " AND id = ?"
        params.append(thread)
    query += " ORDER BY updated_at DESC, id"
    with closing(sqlite3.connect(db.as_uri() + "?mode=ro", uri=True)) as conn:
        for ident, cwd, updated, source, path in conn.execute(query, params):
            if cwd not in roots:
                continue
            if source.startswith("{") and "subagent" in json.loads(source):
                source = "subAgent"
            if source not in CHATS and not (children and source in CHILDREN):
                continue
            if thread is None:
                yield {"id": ident, "cwd": cwd, "updatedAt": updated, "source": source}
                continue
            folder = home / ("archived_sessions" if archived else "sessions")
            recording = Path(path).resolve()
            if not recording.is_relative_to(folder.resolve()) or not recording.name.endswith(
                f"-{ident}.jsonl"
            ):
                raise ValueError("Recording outside the selected session store")
            yield from recorded_items(recording, cwd, ident)
            return
    if thread is not None:
        raise ValueError("Thread not found in the selected directories and session kinds")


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
    parser.add_argument(
        "--local-index", action="store_true",
        help="read scoped metadata and completed events from the local Codex index",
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
    if args.local_index:
        home = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex").resolve()
        for row in local_history(home, roots, args.include_subagents, args.archived, args.id):
            print(json.dumps(row, ensure_ascii=False))
        return
    with server() as call:
        for row in history(call, roots, args.include_subagents, args.archived, args.id):
            print(json.dumps(row, ensure_ascii=False))


if __name__ == "__main__":
    try:
        main()
    except (
        OSError,
        sqlite3.Error,
        KeyError,
        RuntimeError,
        ValueError,
        subprocess.CalledProcessError,
    ) as exc:
        sys.exit(f"devflow history unavailable: {exc}")
