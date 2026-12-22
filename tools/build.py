"""Build the Codex and Claude Code marketplaces and plugin ZIPs."""

import argparse
import hashlib
import json
import posixpath
import re
import shutil
import tempfile
import zipfile
from pathlib import Path

if __package__:
    from . import claude
    from .guide import display, help_for_host, help_reference
else:
    import claude
    from guide import display, help_for_host, help_reference

ROOT = Path(__file__).resolve().parents[1]
HOST = ROOT / "adapters/codex"
SHARED = ROOT / "adapters/shared"
LOCK = json.loads((ROOT / "upstream/lock.json").read_text())
MANIFEST = json.loads((HOST / "plugin.json").read_text())
VERSION = MANIFEST["version"]
ARCHIVE = f"devflow-codex-{VERSION}.zip"
MARKETPLACE_MANIFEST = Path(".agents/plugins/marketplace.json")
PLUGIN_DIR = Path("plugins/devflow")
MARKETPLACES = {
    "codex": (MARKETPLACE_MANIFEST, PLUGIN_DIR, ARCHIVE),
    "claude": (claude.CATALOG, claude.PLUGIN_DIR, f"devflow-claude-{VERSION}.zip"),
}
UPSTREAM = ROOT / "upstream" / LOCK["pstack"]["path"]
KIT = ROOT / "upstream/cursor-team-kit"
KIT_SKILLS = ("deslop", "control-cli", "control-ui")
ROLES = ("poteto-agent", "comment-sicko")
ENTRY_RULES = json.loads((HOST / "entries.json").read_text())
ALIASES = ENTRY_RULES["aliases"]
INTERFACES = ENTRY_RULES["interfaces"]
BINDINGS = json.loads((HOST / "bindings.json").read_text())
SKILL_LINKS = json.loads((HOST / "skill-links.json").read_text())
SKILLS = set(ENTRY_RULES["skills"])
COMMAND_NAMES = {name: ALIASES.get(name, {}).get("name", name) for name in SKILLS}
COMMAND_NAMES.update({name: name for name in COMMAND_NAMES.values()})
MODE = UPSTREAM / "skills/poteto-mode"
ADAPTER = "\nRead [the Codex adapter](../mode/references/codex.md) once per context before following this skill. Use it for host bindings only.\n"
IGNORED = {".DS_Store", "__pycache__", "node_modules"}


def codex_doc_path(source):
    name, _, path = source.partition("/")
    if name == "agents":
        return f"skills/mode/references/roles/{path}"
    return f"skills/{COMMAND_NAMES.get(name, name)}/{path or 'SKILL.md'}"


def codex_link_bindings():
    for source, references in SKILL_LINKS.items():
        folder = posixpath.dirname(codex_doc_path(source))
        for mention, (target, count) in references.items():
            document, separator, section = target.partition("#")
            path = posixpath.relpath(codex_doc_path(document), folder)
            label = mention.replace("**", "").strip("`")
            label = label.removeprefix("$devflow:").removeprefix("/")
            label = COMMAND_NAMES.get(label, label)
            yield {
                "host": "codex",
                "reason": f"Link the workflow reference to {target}",
                "from": mention,
                "to": f"[{label}]({path}{separator}{section})",
                "targets": {source: count},
            }


BINDINGS.extend(codex_link_bindings())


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


def bind_body(original, body, target="codex"):
    if original == "poteto-help":
        body = display(help_for_host(body, target), target)
    else:
        for binding in BINDINGS:
            if binding.get("host", target) != target:
                continue
            expected = binding["targets"].get(original)
            if expected is None:
                continue
            old = binding["from"]
            if not old or body.count(old) != expected:
                raise ValueError(f"Unexpected binding target in {original}: {old}")
            body = body.replace(old, binding["to"])
    if target == "claude":
        body = claude.bind(original, body, COMMAND_NAMES)
    return body


def render_skill(source, add, target):
    name, header, explicit = entry(source)
    original = source.parent.name
    folder = f"skills/{name}"
    _, original_header, original_body = source.read_text().split("---\n", 2)
    body = bind_body(original, original_body, target)
    adapter = ADAPTER
    if target == "claude":
        adapter = claude.ADAPTER
        if name == "setup":
            header = header.replace("for Codex", "for Claude Code")
            body = "\n" + (claude.HOST / "setup.md").read_text()
        header = claude.commands(header, COMMAND_NAMES).removesuffix("---\n")
        if explicit:
            header += "disable-model-invocation: true\n"
        for line in original_header.splitlines():
            if line.startswith("paths: "):
                header += line + "\n"
        header += "---\n"

    prefix = adapter if name in ENTRY_RULES["requiresAdapter"] else ""
    if name == "setup":
        add(folder + "/automatic-mode.md", SHARED / "setup-mode.md")
        prefix += (
            "\nFor a request about external review or its gateway, follow only "
            "[external review setup](../mode/references/external-review.md#setup).\n"
            "\nFor full setup or requests about automatic mode, start with "
            "[automatic mode settings](./automatic-mode.md). For full setup or requests about "
            "role models and budgets, follow the model steps below. During full setup, "
            "offer [external review setup](../mode/references/external-review.md#setup) "
            "after the model choices.\n"
        )
    # Keep long entries in supporting files, with the same relative paths.
    if len((header + prefix + body).encode()) > 8000:
        add(folder + "/instructions.md", body)
        body = "\nRead [the full skill](./instructions.md) in full before acting. Follow it from this directory.\n"
    add(folder + "/SKILL.md", header + prefix + body)

    if target == "codex":
        render_codex_interface(name, explicit, add)
    for rel in ENTRY_RULES["resources"].get(original, []):
        resource = source.parent / rel
        resource_key = f"{original}/{rel}"
        if target == "codex" and resource_key in SKILL_LINKS:
            add(f"{folder}/{rel}", bind_body(resource_key, resource.read_text()))
        else:
            add(f"{folder}/{rel}", resource)


def render_codex_interface(name, explicit, add):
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
    add(f"skills/{name}/agents/openai.yaml", metadata)


def runtime_files(target="codex"):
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
    selected = SKILLS | set(KIT_SKILLS) | {
        f"poteto-mode/playbooks/{name}.md" for name in books
    }
    selected.update(f"agents/{role}.md" for role in ROLES)
    selected.update(
        f"{name}/{rel}"
        for name, resources in ENTRY_RULES["resources"].items()
        for rel in resources
        if rel.endswith(".md")
    )
    targets = {name for rule in BINDINGS for name in rule["targets"]}
    configured = (
        targets
        | ALIASES.keys()
        | ENTRY_RULES["resources"].keys()
        | ENTRY_RULES["descriptions"].keys()
    )
    if configured - selected:
        raise ValueError(f"Unpackaged binding source: {sorted(configured - selected)}")
    public_names = set(KIT_SKILLS) | {
        ALIASES.get(name, {}).get("name", name) for name in SKILLS
    }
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

    notice = (HOST / "NOTICE.md").read_text()
    if target == "codex":
        add("plugin.json", HOST / "plugin.json")
        add("assets/devflow.svg", HOST / "assets/devflow.svg")
        add("hooks/hooks.json", HOST / "hooks/hooks.json")
        add("hooks/session-start.ps1", HOST / "hooks/session-start.ps1")
    else:
        manifest = json.loads((claude.HOST / "plugin.json").read_text())
        manifest["version"] = VERSION
        add(".claude-plugin/plugin.json", json.dumps(manifest, indent=2) + "\n")
        add("hooks/hooks.json", claude.HOST / "hooks/hooks.json")
        notice = notice.replace("for Codex", "for Claude Code")
    for name in ("session-start.sh", "mode-routing.md"):
        add(f"hooks/{name}", SHARED / "hooks" / name)
    add(
        "LICENSE",
        "\n".join(
            (notice, (UPSTREAM / "LICENSE").read_text(), (KIT / "LICENSE").read_text())
        ),
    )
    for original in ENTRY_RULES["skills"]:
        render_skill(UPSTREAM / "skills" / original / "SKILL.md", add, target)
    for name in ENTRY_RULES["requiresAdapter"]:
        if f"skills/{name}/SKILL.md" not in files:
            raise ValueError(f"Missing adapter consumer: {name}")

    for name in books:
        rel = f"playbooks/{name}.md"
        source = (
            HOST / "overrides/opening-a-pr.md" if name == "opening-a-pr" else MODE / rel
        )
        add(
            f"skills/mode/{rel}",
            bind_body(f"poteto-mode/{rel}", source.read_text(), target),
        )
    add("skills/mode/scripts/worktree-audit.sh", HOST / "overrides/worktree-audit.sh")
    add("skills/mode/scripts/external_review.py", SHARED / "external_review.py")
    add("skills/mode/references/external-review.md", SHARED / "external-review.md")
    if target == "codex":
        add("skills/mode/scripts/history.py", HOST / "history.py")
        add("skills/mode/references/codex.md", HOST / "adapter.md")
        for role in ROLES:
            original = f"agents/{role}.md"
            add(
                codex_doc_path(original),
                bind_body(original, (UPSTREAM / original).read_text()),
            )
    else:
        add("skills/mode/references/claude.md", claude.HOST / "adapter.md")
        add("skills/mode/references/models.md", claude.HOST / "models.md")
        add("agents/poteto-agent.md", claude.HOST / "poteto-agent.md")
        add(
            "agents/comment-sicko.md",
            claude.commands(
                (UPSTREAM / "agents/comment-sicko.md").read_text(), COMMAND_NAMES
            ),
        )
    for name in KIT_SKILLS:
        source = KIT / f"skills/{name}/SKILL.md"
        if target == "codex":
            render_skill(source, add, target)
        else:
            add(f"skills/mode/references/{name}.md", source)
    for name in ("prompting.md", "recipes.md"):
        source = UPSTREAM / "skills/poteto-help/references" / name
        add(f"skills/help/references/{name}", help_reference(source.read_text(), target))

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
        stage = Path(tmp)
        for host, (catalog_path, plugin_dir, archive) in MARKETPLACES.items():
            current = out / host
            if current.is_symlink() or (
                current.exists() and not (current / catalog_path).is_file()
            ):
                raise ValueError(f"Not a generated marketplace: {current}")
            files = runtime_files(host)
            write_plugin(stage / host / plugin_dir, files)
            catalog = stage / host / catalog_path
            catalog.parent.mkdir(parents=True)
            shutil.copyfile(ROOT / catalog_path, catalog)
            pack(files, stage / archive)

        for host, (_, _, archive) in MARKETPLACES.items():
            replace_directory(stage / host, out / host, stage / f"previous-{host}")
            (stage / archive).replace(out / archive)


def replace_directory(staged, current, previous):
    if current.exists():
        current.rename(previous)
    try:
        staged.rename(current)
    except OSError:
        if previous.exists():
            previous.rename(current)
        raise


def check(out):
    """Compare a clean build with the actual archive and local marketplace."""
    with tempfile.TemporaryDirectory() as tmp:
        ref = Path(tmp)
        build(ref)
        for host, (_, _, archive) in MARKETPLACES.items():
            if git_object(ref / host) != git_object(out / host):
                raise ValueError(f"Marketplace for {host} differs from a clean build")
            with (
                zipfile.ZipFile(out / archive) as actual,
                zipfile.ZipFile(ref / archive) as expected,
            ):
                if actual.namelist() != expected.namelist():
                    raise ValueError(f"ZIP file list differs from a clean build: {archive}")
                for file in expected.namelist():
                    if (
                        actual.read(file) != expected.read(file)
                        or actual.getinfo(file).external_attr
                        != expected.getinfo(file).external_attr
                    ):
                        raise ValueError(f"Changed ZIP entry in {archive}: {file}")


def sync_marketplace(out, root):
    """Replace the packages published by the Git marketplaces."""
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        stage = Path(tmp)
        for host, (_, plugin_dir, _) in MARKETPLACES.items():
            shutil.copytree(out / host / plugin_dir, stage / plugin_dir)
        for host, (_, plugin_dir, _) in MARKETPLACES.items():
            plugin = root / plugin_dir
            plugin.parent.mkdir(parents=True, exist_ok=True)
            replace_directory(stage / plugin_dir, plugin, stage / f"previous-{host}")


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
        help="Build and sync the package used by the Git marketplace",
    )
    args = parser.parse_args()
    out = ROOT / "dist"
    if not args.check:
        build(out)
    check(out)
    if args.sync_marketplace:
        sync_marketplace(out, ROOT)
        for _, plugin_dir, _ in MARKETPLACES.values():
            print(f"Synced {plugin_dir}/")
    for _, _, archive in MARKETPLACES.values():
        print(f"{out / archive}   pstack {LOCK['pstackVersion']}   {LOCK['pstack']['tree']}")
