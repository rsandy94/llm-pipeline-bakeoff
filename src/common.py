"""Shared helpers: paths, config, prompt filling, hashing (LF-normalised), JSON IO, schema text."""
import hashlib
import json
import os
import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
SCHEMAS = ROOT / "schemas"
PROMPTS = ROOT / "prompts"


def load_env(path=None) -> list:
    """Load KEY=value lines from the gitignored .env into os.environ. Real environment variables win.
    Returns the NAMES that were set from the file (never values)."""
    p = Path(path or ROOT / ".env")
    if not p.exists():
        return []
    loaded = []
    for line in p.read_text(encoding="utf-8-sig").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k = k.strip().removeprefix("export ").strip()
        v = v.strip().strip("\"'")
        if k and v and not os.environ.get(k):
            os.environ[k] = v
            loaded.append(k)
    return loaded


def load_config(path=None):
    return yaml.safe_load(Path(path or ROOT / "config.yaml").read_text(encoding="utf-8"))


def read_text(path) -> str:
    """Read text with LF line endings regardless of platform (hashes must match everywhere)."""
    return Path(path).read_bytes().decode("utf-8").replace("\r\n", "\n")


def sha256_text(s: str) -> str:
    return hashlib.sha256(s.replace("\r\n", "\n").encode("utf-8")).hexdigest()


def sha256_file(path) -> str:
    return sha256_text(read_text(path))


def write_json(path, obj):
    """Atomic JSON write (temp file + rename) so a crash never leaves a half-written cache entry."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_bytes((json.dumps(obj, indent=1, ensure_ascii=False) + "\n").encode("utf-8"))
    os.replace(tmp, path)


def read_json(path):
    return json.loads(read_text(path))


def safe(s: str) -> str:
    return re.sub(r"[^A-Za-z0-9_.-]+", "-", str(s))


def schema_files():
    return sorted(p for p in SCHEMAS.glob("*/*.json") if p.parent.name != "gold")


def load_schemas():
    return {s["table"]: s for s in (read_json(p) for p in schema_files())}


def load_truth():
    return read_json(SCHEMAS / "truth.json")


def gold_yaml(table: str) -> str:
    return read_text(SCHEMAS / "gold" / f"{table}.yaml")


def schema_text(schema: dict) -> str:
    """What the model sees: table, description and one line per column (name, type, comment)."""
    cols = ",\n".join("  " + json.dumps(c, ensure_ascii=False, separators=(",", ":")) for c in schema["columns"])
    head = json.dumps({"table": schema["table"], "description": schema["description"]}, separators=(",", ":"))
    return head[:-1] + ',"columns":[\n' + cols + "\n]}"


def fill(template: str, **kw) -> str:
    for k, v in kw.items():
        template = template.replace("{{" + k + "}}", v)
    assert "{{" not in template, "unfilled placeholder in prompt"
    return template


def prompt_template(name: str) -> str:
    return read_text(PROMPTS / f"{name}.md")


def prompt_hashes():
    return {p.name: sha256_file(p) for p in sorted(PROMPTS.glob("*.md"))}
