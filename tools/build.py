"""Build the local Codex marketplace and the standalone devflow plugin ZIP."""

import argparse
import hashlib
import json
import re
import shutil
import tempfile
import zipfile
from pathlib import Path

if __package__:
    from .guide import display, help_for_codex, help_reference
else:
    from guide import display, help_for_codex, help_reference

ROOT = Path(__file__).resolve().parents[1]
HOST = ROOT / "codex"
LOCK = json.loads((ROOT / "upstream/lock.json").read_text())
MANIFEST = json.loads((HOST / "plugin.json").read_text())
VERSION = MANIFEST["version"]
ARCHIVE = f"devflow-codex-{VERSION}.zip"
MARKETPLACE_MANIFEST = Path(".agents/plugins/marketplace.json")
PLUGIN_DIR = Path("plugins/devflow")
UPSTREAM = ROOT / "upstream" / LOCK["pstack"]["path"]
KIT = ROOT / "upstream/cursor-team-kit"
ENTRY_RULES = json.loads((HOST / "entries.json").read_text())
ALIASES = ENTRY_RULES["aliases"]
INTERFACES = ENTRY_RULES["interfaces"]
BINDINGS = json.loads((HOST / "bindings.json").read_text())
SKILLS = set(ENTRY_RULES["skills"])
MODE = UPSTREAM / "skills/poteto-mode"
ADAPTER = "\nRead [the Codex adapter](../mode/references/codex.md) once per context before following this skill. Use it for host bindings only.\n"
IGNORED = {".DS_Store", "__pycache__", "node_modules"}


def git_object(path):
    """Match Git's blob/tree IDs, including the executable bit, without requiring a clone."""
    if path.is_symlink():
        raise ValueError(f"Unexpected symlink: {path}")
    if path.is_file():
        kind, data = "blob", path.read_bytes()
    else:
        kind = "tree"
        entries = []
        for child in path.iterdir():
            if child.name in IGNORED:
                continue
            name = child.name.encode()
            mode = (
                b"40000"
                if child.is_dir()
                else (b"100755" if child.stat().st_mode & 0o111 else b"100644")
            )
            key = name + (b"/" if child.is_dir() else b"")
            entries.append((key, mode + b" " + name + b"\0" + git_object(child)))
        data = b"".join(entry for _, entry in sorted(entries))
    return hashlib.sha1(f"{kind} {len(data)}\0".encode() + data).digest()


def verify_tree(source):
    if git_object(source).hex() != LOCK["pstack"]["tree"]:
        raise ValueError(f"pstack differs from {LOCK['ref']}: {source}")


def entry(source):
    # The pinned skills have simple scalar names, quoted/plain or folded descriptions.
    # The model description stays separate from the localized interface.
    header = source.read_text().split("---\n", 2)[1]
    original = source.parent.name
    if f"name: {original}\n" not in header:
        raise ValueError(f"Skill name mismatch: {source}")
    if original in ALIASES:
        name = ALIASES[original]["name"]
        description = json.dumps(ALIASES[original]["description"])
    elif original in ENTRY_RULES["descriptions"]:
        name = original
        description = json.dumps(ENTRY_RULES["descriptions"][original])
    else:
        name = original
        description = re.search(r"(?m)^description: (.*(?:\n +.*)*)", header)[1]
        description = re.sub(
            r"(?<![\w./:-])/([a-z][a-z0-9-]*)\b",
            lambda m: (
                "$devflow:" + ALIASES.get(m[1], {}).get("name", m[1])
                if m[1] in SKILLS
                else m[0]
            ),
            description,
        )
    if (
        not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name)
        or len("devflow:" + name) > 64
    ):
        raise ValueError(f"Invalid Codex skill name: {name}")
    return (
        name,
        f"---\nname: {name}\ndescription: {description}\n---\n",
        "disable-model-invocation: true" in header.splitlines(),
    )


def bind_body(original, body):
    if original == "poteto-help":
        return display(help_for_codex(body))
    for binding in BINDINGS:
        expected = binding["targets"].get(original)
        if expected is None:
            continue
        old = binding["from"]
        if not old or body.count(old) != expected:
            raise ValueError(f"Unexpected binding target in {original}: {old}")
        body = body.replace(old, binding["to"])
    return body


def render_skill(source, add):
    name, header, explicit = entry(source)
    original = source.parent.name
    folder = f"skills/{name}"
    body = bind_body(original, source.read_text().split("---\n", 2)[2])
    prefix = ADAPTER if name in ENTRY_RULES["requiresAdapter"] else ""
    # Codex CLI 0.179 clipped the plugin entry after ~8 kB. Keep the original relative base.
    if len((header + prefix + body).encode()) > 8000:
        add(folder + "/instructions.md", body)
        body = "\nRead [the full skill](./instructions.md) in full before acting. Follow it from this directory.\n"
    add(folder + "/SKILL.md", header + prefix + body)
    interface = INTERFACES[name]
    display_name = f"{interface['name_prefix']} {interface['display_name']}"
    if len(display_name) > 64:
        raise ValueError(f"Codex skill display name exceeds 64 characters: {name}")
    labels = {
        "display_name": display_name,
        "short_description": interface["short_description"],
    }
    metadata = "interface:\n" + "".join(
        f"  {field}: {json.dumps(value, ensure_ascii=False)}\n"
        for field, value in labels.items()
    )
    if explicit:
        metadata += "\npolicy:\n  allow_implicit_invocation: false\n"
    add(folder + "/agents/openai.yaml", metadata)
    for rel in ENTRY_RULES["resources"].get(original, []):
        add(f"{folder}/{rel}", source.parent / rel)


def runtime_files():
    """Resolve one allowlist for both outputs. Never include a directory by discovery."""
    verify_tree(UPSTREAM)
    if (
        json.loads((UPSTREAM / "plugin.json").read_text())["version"]
        != LOCK["pstackVersion"]
    ):
        raise ValueError("Unexpected upstream version")
    for rel, sha in LOCK["cursor-team-kit"].items():
        if git_object(KIT / rel).hex() != sha:
            raise ValueError(f"cursor-team-kit source mismatch: {rel}")

    books = ENTRY_RULES["playbooks"]
    selected = SKILLS | {f"poteto-mode/playbooks/{name}.md" for name in books}
    targets = {name for rule in BINDINGS for name in rule["targets"]}
    configured = (
        targets
        | ALIASES.keys()
        | ENTRY_RULES["resources"].keys()
        | ENTRY_RULES["descriptions"].keys()
    )
    if configured - selected:
        raise ValueError(f"Unpackaged binding source: {sorted(configured - selected)}")
    public_names = {ALIASES.get(name, {}).get("name", name) for name in SKILLS}
    if INTERFACES.keys() != public_names:
        raise ValueError(
            "Skill interface names differ from the distribution: "
            f"missing {sorted(public_names - INTERFACES.keys())}, "
            f"unknown {sorted(INTERFACES.keys() - public_names)}"
        )
    files = {}

    def add(name, source):
        path = Path(name)
        if (
            path.is_absolute()
            or ".." in path.parts
            or path.as_posix() != name
            or name in files
        ):
            raise ValueError(f"Invalid or duplicate runtime path: {name}")
        mode = 0o644
        if isinstance(source, Path):
            if source.is_symlink() or not source.is_file():
                raise ValueError(f"Missing or invalid runtime file: {source}")
            if source.stat().st_mode & 0o111:
                mode = 0o755
            data = source.read_bytes()
        else:
            data = source.encode("utf-8")
        files[name] = data, mode

    add("plugin.json", HOST / "plugin.json")
    add("assets/devflow.svg", HOST / "assets/devflow.svg")
    add(
        "LICENSE",
        "\n".join(
            p.read_text()
            for p in (HOST / "NOTICE.md", UPSTREAM / "LICENSE", KIT / "LICENSE")
        ),
    )
    for original in ENTRY_RULES["skills"]:
        render_skill(UPSTREAM / "skills" / original / "SKILL.md", add)
    for name in ENTRY_RULES["requiresAdapter"]:
        if f"skills/{name}/SKILL.md" not in files:
            raise ValueError(f"Missing adapter consumer: {name}")

    for name in books:
        rel = f"playbooks/{name}.md"
        if name == "opening-a-pr":
            add(f"skills/mode/{rel}", HOST / "overrides/opening-a-pr.md")
        else:
            add(
                f"skills/mode/{rel}",
                bind_body(f"poteto-mode/{rel}", (MODE / rel).read_text()),
            )
    add("skills/mode/scripts/worktree-audit.sh", HOST / "overrides/worktree-audit.sh")
    add("skills/mode/scripts/history.py", HOST / "history.py")
    add("skills/mode/references/codex.md", HOST / "adapter.md")
    for role in ("poteto-agent", "comment-sicko"):
        add(f"skills/mode/references/roles/{role}.md", UPSTREAM / f"agents/{role}.md")
    for tool in ("deslop", "control-cli", "control-ui"):
        add(f"skills/mode/references/{tool}.md", KIT / f"skills/{tool}/SKILL.md")
    for name in ("prompting.md", "recipes.md"):
        source = UPSTREAM / "skills/poteto-help/references" / name
        add(f"skills/help/references/{name}", help_reference(source.read_text()))

    # Node must treat the TypeScript entry as ESM even under a CommonJS parent.
    module = "skills/statechart/scripts/package.json"
    if json.loads((UPSTREAM / module).read_text())["type"] != "module":
        raise ValueError("Unexpected statechart module format")
    add(module, '{"type":"module"}\n')
    return files


def write_plugin(root, files):
    for name, (data, mode) in files.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        path.chmod(mode)


def pack(files, target):
    with zipfile.ZipFile(target, "w") as archive:
        for name, (data, mode) in sorted(files.items()):
            info = zipfile.ZipInfo(name)
            info.create_system = 3
            info.external_attr = (0o100000 | mode) << 16
            archive.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED)


def build(out):
    out.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        tmp = Path(tmp)
        market = tmp / "codex"
        files = runtime_files()
        write_plugin(market / PLUGIN_DIR, files)
        catalog = market / MARKETPLACE_MANIFEST
        catalog.parent.mkdir(parents=True)
        shutil.copyfile(HOST / "marketplace.json", catalog)
        pack(files, tmp / ARCHIVE)
        current = out / "codex"
        if current.exists():
            if (
                current.is_symlink()
                or not (current / MARKETPLACE_MANIFEST).is_file()
            ):
                raise ValueError(f"Not a generated marketplace: {current}")
            current.rename(tmp / "previous")
        market.rename(current)
        (tmp / ARCHIVE).replace(out / ARCHIVE)


def check(out):
    """Compare a clean build with the actual archive and local marketplace."""
    with tempfile.TemporaryDirectory() as tmp:
        ref = Path(tmp)
        build(ref)
        if git_object(ref / "codex") != git_object(out / "codex"):
            raise ValueError("Marketplace differs from a clean build")
        with (
            zipfile.ZipFile(out / ARCHIVE) as actual,
            zipfile.ZipFile(ref / ARCHIVE) as expected,
        ):
            if actual.namelist() != expected.namelist():
                raise ValueError("ZIP file list differs from a clean build")
            for file in expected.namelist():
                if (
                    actual.read(file) != expected.read(file)
                    or actual.getinfo(file).external_attr
                    != expected.getinfo(file).external_attr
                ):
                    raise ValueError(f"Changed ZIP entry: {file}")


def sync_marketplace(out, root):
    """Install the verified distribution at the paths used by the Git marketplace."""
    market = out / "codex"
    catalog = root / MARKETPLACE_MANIFEST
    plugin = root / PLUGIN_DIR
    catalog.parent.mkdir(parents=True, exist_ok=True)
    plugin.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(dir=out) as tmp:
        stage = Path(tmp)
        staged_catalog = stage / catalog.name
        staged_plugin = stage / plugin.name
        previous_plugin = stage / "previous"
        shutil.copy2(market / MARKETPLACE_MANIFEST, staged_catalog)
        shutil.copytree(market / PLUGIN_DIR, staged_plugin)

        if plugin.exists():
            plugin.rename(previous_plugin)
        try:
            staged_plugin.rename(plugin)
            staged_catalog.replace(catalog)
        except OSError:
            if not staged_plugin.exists():
                plugin.rename(staged_plugin)
            if previous_plugin.exists():
                previous_plugin.rename(plugin)
            raise


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--check",
        action="store_true",
        help="Check existing outputs without replacing them",
    )
    mode.add_argument(
        "--sync-marketplace",
        action="store_true",
        help="Build and sync the installable Git marketplace in the repository root",
    )
    args = parser.parse_args()
    out = ROOT / "dist"
    if not args.check:
        build(out)
    check(out)
    if args.sync_marketplace:
        sync_marketplace(out, ROOT)
        print(f"Synced {MARKETPLACE_MANIFEST} and {PLUGIN_DIR}/")
    print(
        f"{out / ARCHIVE}   pstack {LOCK['pstackVersion']}   {LOCK['pstack']['tree']}"
    )
