"""Opt-in DevFlow reviewer. JSON in and out. Only models, probe and review use the network."""

import http.client
import json
import os
import re
import sys
import tempfile
from contextlib import closing
from pathlib import Path
from urllib.parse import urlsplit

MAX_RESPONSE = 8 * 1024 * 1024


class Invalid(Exception):
    pass


class Unavailable(Exception):
    pass


def config_path():
    directory = os.environ.get("DEVFLOW_CONFIG_DIR")
    if directory:
        return Path(directory) / "external-review.json"
    root = os.environ.get("XDG_CONFIG_HOME")
    if not root and os.name == "nt":
        root = os.environ.get("APPDATA")
    return (Path(root) if root else Path.home() / ".config") / "devflow/external-review.json"


def read_json(data):
    try:
        return json.loads(data.decode("utf-8"))
    except (ValueError, RecursionError):
        raise Invalid("expected UTF-8 JSON")


def identifier(value):
    return isinstance(value, str) and bool(value) and value.isprintable() and value == value.strip()


def vendor(value):
    return (
        isinstance(value, str)
        and re.fullmatch(r"[a-z][a-z0-9_-]*", value)
        and value not in ("unknown", "auto", "inherit-parent")
    )


def validate_gateway(gateway):
    if not isinstance(gateway, dict) or gateway.keys() - {"base_url", "api_key_env"}:
        raise Invalid("gateway accepts only base_url and optional api_key_env")
    env = gateway.get("api_key_env", "")
    if "api_key_env" in gateway and not (
        isinstance(env, str) and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", env)
    ):
        raise Invalid("api_key_env must name an environment variable")
    url = gateway.get("base_url")
    if not identifier(url) or re.search(r"[\s?#\\]", url):
        raise Invalid("expected base_url without whitespace, query or fragment")
    try:
        parsed = urlsplit(url)
        if (
            parsed.scheme not in ("http", "https")
            or not parsed.hostname
            or parsed.username is not None
        ):
            raise ValueError
        if parsed.port == 0:
            raise ValueError
    except ValueError:
        raise Invalid("expected HTTP(S) base_url without embedded credentials")


def validate_config(config):
    if not isinstance(config, dict) or not isinstance(config.get("enabled"), bool):
        raise Invalid("enabled must be true or false")
    if config == {"enabled": False}:
        return
    if config.keys() != {"enabled", "gateway", "reviewers"}:
        raise Invalid("expected enabled, gateway and reviewers")
    validate_gateway(config["gateway"])
    reviewers = config["reviewers"]
    if not isinstance(reviewers, list) or not reviewers:
        raise Invalid("expected an ordered, nonempty list of reviewers")
    seen = set()
    for item in reviewers:
        if (
            not isinstance(item, dict)
            or item.keys() - {"model", "vendor", "response_model"}
            or not identifier(item.get("model"))
            or not vendor(item.get("vendor"))
            or ("response_model" in item and not identifier(item["response_model"]))
        ):
            raise Invalid(
                "each reviewer needs a model, canonical vendor and optional response_model"
            )
        if item["model"] in seen:
            raise Invalid("duplicate reviewer model")
        seen.add(item["model"])


def load(path):
    try:
        config = read_json(path.read_bytes())
    except FileNotFoundError:
        return {"enabled": False}
    validate_config(config)
    return config


def save(path, config):
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    temp = None
    try:
        with tempfile.NamedTemporaryFile(
            dir=path.parent, mode="w", encoding="utf-8", delete=False
        ) as temp:
            json.dump(config, temp, indent=2)
            temp.write("\n")
        os.replace(temp.name, path)
    finally:
        if temp is not None:
            Path(temp.name).unlink(missing_ok=True)


def request(gateway, endpoint, payload=None):
    url = urlsplit(gateway["base_url"])
    headers = {"Accept": "application/json"}
    token = None
    if "api_key_env" in gateway:
        token = os.environ.get(gateway["api_key_env"])
        if not token or not re.fullmatch(r"[!-~]+", token):
            raise Unavailable("gateway credential missing or invalid")
        headers["Authorization"] = "Bearer " + token
    body = None
    if payload is not None:
        body = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
    transport = http.client.HTTPSConnection if url.scheme == "https" else http.client.HTTPConnection
    try:
        path = url.path.rstrip("/") + "/" + endpoint
        with closing(transport(url.netloc, timeout=60)) as connection:
            connection.request("POST" if body else "GET", path, body, headers)
            response = connection.getresponse()
            if response.status != 200:
                raise Unavailable(f"gateway HTTP {response.status}")
            data = response.read(MAX_RESPONSE + 1)
            if len(data) > MAX_RESPONSE:
                raise Unavailable("gateway response too large")
            result = read_json(data)
    except (OSError, http.client.HTTPException, ValueError):
        raise Unavailable("gateway connection failed or timed out")
    except Invalid:
        raise Unavailable("invalid gateway JSON")
    if not isinstance(result, dict) or "error" in result:
        raise Unavailable("invalid gateway response")
    if token and token in json.dumps(result, ensure_ascii=False):
        raise Unavailable("gateway echoed a credential")
    return result


def complete(gateway, item, prompt, probe=False):
    payload = {
        "model": item["model"],
        "stream": False,
        "messages": [{"role": "user", "content": prompt}],
    }
    result = request(gateway, "chat/completions", payload)
    actual = result.get("model")
    if not identifier(actual):
        raise Unavailable("missing response model ID")
    expected = item.get("response_model", None if probe else item["model"])
    if expected and actual != expected:
        raise Unavailable("unexpected response model ID")
    try:
        (choice,) = result["choices"]
        message = choice["message"]
        text = message["content"]
        if (
            choice["finish_reason"] != "stop"
            or message.get("refusal")
            or message.get("role", "assistant") != "assistant"
        ):
            raise Unavailable("incomplete or refused completion")
        if isinstance(text, str) and text.strip():
            return actual, text
    except (KeyError, TypeError, ValueError):
        pass
    raise Unavailable("invalid or empty completion")


def probe(config):
    if not config["enabled"]:
        raise Invalid("probe needs an enabled draft")
    attempted = []
    for item in config["reviewers"]:
        attempted.append(item["model"])
        try:
            actual, _ = complete(config["gateway"], item, "Reply only with OK.", probe=True)
        except Unavailable as exc:
            return {"status": "unavailable", "reason": str(exc), "attempted": attempted}
        if actual != item["model"]:
            item["response_model"] = actual
        else:
            item.pop("response_model", None)
    return {"status": "ok", "config": config}


def review(config, batch):
    if not isinstance(batch, dict) or batch.keys() != {"workflow", "source_vendors", "prompts"}:
        raise Invalid("expected workflow, source_vendors and prompts")
    workflow, sources, prompts = batch["workflow"], batch["source_vendors"], batch["prompts"]
    if workflow not in ("arena", "eval", "show-me-your-work", "no-prose"):
        raise Invalid("unknown review workflow")
    if not isinstance(sources, list) or not all(vendor(source) for source in sources):
        raise Invalid("expected a list of canonical source vendors")
    if (
        not isinstance(prompts, list)
        or not prompts
        or not all(isinstance(prompt, str) and prompt.strip() for prompt in prompts)
    ):
        raise Invalid("expected a nonempty list of nonempty prompts")
    attempted = []
    if not sources and workflow not in ("arena", "eval"):
        return {"status": "unavailable", "reason": "source vendor required", "attempted": attempted}
    reason = "no independent reviewer"
    for item in config["reviewers"]:
        if item["vendor"] in sources:
            continue
        attempted.append(item["model"])
        answers = []
        try:
            for prompt in prompts:
                actual, answer = complete(config["gateway"], item, prompt)
                answers.append(answer)
        except Unavailable as exc:
            reason = str(exc)
            if answers:
                return {
                    "status": "unavailable",
                    "reason": reason,
                    "attempted": attempted,
                    "incomplete": True,
                }
            continue
        return {
            "status": "ok",
            "requested_model": item["model"],
            "model": actual,
            "vendor": item["vendor"],
            "vendor_verified": bool(sources),
            "answers": answers,
            "attempted": attempted,
        }
    return {"status": "unavailable", "reason": reason, "attempted": attempted}


def run(command, path):
    if command in ("status", "review"):
        config = load(path)
        if command == "status":
            return {
                "status": "ready" if config["enabled"] else "disabled",
                "path": str(path),
                "config": config,
            }
        if not config["enabled"]:
            return {"status": "disabled", "attempted": []}
        return review(config, read_json(sys.stdin.buffer.read()))
    if command not in ("models", "probe", "save"):
        raise Invalid("expected status, models, probe, save or review")
    data = read_json(sys.stdin.buffer.read())
    if command == "models":
        validate_gateway(data)
        rows = request(data, "models").get("data")
        if not isinstance(rows, list) or not all(
            isinstance(row, dict) and identifier(row.get("id")) for row in rows
        ):
            raise Unavailable("invalid model list")
        return {"status": "ok", "models": list(dict.fromkeys(row["id"] for row in rows))}
    validate_config(data)
    if command == "probe":
        return probe(data)
    if data == {"enabled": False}:
        data = dict(load(path), enabled=False)
    save(path, data)
    return {"status": "ok", "path": str(path)}


if __name__ == "__main__":
    try:
        result = run(sys.argv[1] if len(sys.argv) == 2 else "", config_path())
    except Invalid as error:
        result = {"status": "error", "reason": str(error)}
    except Unavailable as error:
        result = {"status": "unavailable", "reason": str(error)}
    except (OSError, RuntimeError):
        result = {"status": "error", "reason": "cannot access DevFlow configuration"}
    print(json.dumps(result, separators=(",", ":")))
    sys.exit(1 if result["status"] in ("error", "unavailable") else 0)
