"""Per-judge configuration; JSON subset of YAML 1.2 needs no new dependencies."""

import json
import os
import re
from dataclasses import replace
from pathlib import Path

from adaptive_rag.annotation32.config import load_config
from adaptive_rag.annotation32.prompt_v2 import PROMPT_VERSION

DEFAULT = Path("configs/annotation32/judges.yaml")
SCHEMA_VERSION = "graded-evidence-3.1-v1"


def definitions(path=DEFAULT):
    # The shipped .yaml is JSON, a YAML 1.2 subset. Optional PyYAML supports other YAML syntax.
    raw = path.read_text(encoding="utf-8-sig")
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        try:
            import yaml
        except ImportError:
            raise ValueError("Use the shipped JSON-compatible YAML syntax") from None
        data = yaml.safe_load(raw)
    rows = data.get("judges") if isinstance(data, dict) else None
    if not isinstance(rows, list) or not rows:
        raise ValueError("At least one judge is required")
    required = {
        "judge_id",
        "provider",
        "model_id",
        "model_revision",
        "quantization",
        "base_url_env",
        "api_key_env",
        "temperature",
        "max_tokens",
        "concurrency",
        "prompt_version",
        "schema_version",
    }
    result = {}
    models = set()
    for r in rows:
        if not isinstance(r, dict) or not required <= r.keys():
            raise ValueError("Incomplete judge definition")
        if set(r) - (
            required | {"model_id_verified", "expected_quantization", "timeout", "max_retries"}
        ):
            raise ValueError("Unsupported field; secrets belong only in referenced env variables")
        key = r["judge_id"]
        if (
            not isinstance(key, str)
            or not re.fullmatch(r"[a-z][a-z0-9_-]{0,31}", key)
            or key in result
        ):
            raise ValueError("Judge IDs must be unique safe identifiers")
        if r["provider"] != "lmstudio" or not isinstance(r["model_id"], str) or not r["model_id"]:
            raise ValueError("Only explicit local LM Studio models are supported")
        if r["model_id"] in models:
            raise ValueError("Distinct judges require distinct configured model identifiers")
        if r["prompt_version"] != PROMPT_VERSION or r["schema_version"] != SCHEMA_VERSION:
            raise ValueError("Only the frozen annotation_v2/schema are authorized")
        for name in ("base_url_env", "api_key_env"):
            if not isinstance(r[name], str) or not re.fullmatch(r"[A-Z][A-Z0-9_]*", r[name]):
                raise ValueError("Endpoint/key must reference environment variable names")
        if (
            r["temperature"],
            r["max_tokens"],
            r["concurrency"],
            r.get("timeout", 120),
            r.get("max_retries", 3),
        ) != (0, 512, 1, 120, 3):
            raise ValueError("Use the approved serial generation parameters")
        result[key] = dict(r)
        models.add(r["model_id"])
    return result


def environment(path=Path(".env"), environ=None):
    values = {}
    if path.exists():
        for line in path.read_text(encoding="utf-8-sig").splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            m = re.fullmatch(r"(?:export\s+)?([A-Z][A-Z0-9_]*)\s*=\s*(.*)", line)
            if not m:
                raise ValueError("Invalid local env syntax; values omitted")
            key, value = m.groups()
            if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
                value = value[1:-1]
            values[key] = value
    values.update(os.environ if environ is None else environ)
    return values


def connection(judge, env_file=Path(".env"), environ=None):
    values = environment(env_file, environ)
    if not values.get(judge["base_url_env"]):
        raise ValueError("Configure the referenced LAN endpoint environment variable")
    values["OPENAI_BASE_URL"] = values[judge["base_url_env"]]
    values["OPENAI_API_KEY"] = values.get(judge["api_key_env"], "")
    # No edits to .env; only the expected judge identity differs between sequential runs.
    c = load_config(env_file, values)
    return replace(
        c,
        model=judge["model_id"],
        model_revision=judge["model_revision"],
        quantization=judge["quantization"],
        temperature=judge["temperature"],
        max_tokens=judge["max_tokens"],
        max_concurrency=judge["concurrency"],
        timeout=judge.get("timeout", 120),
        max_retries=judge.get("max_retries", 3),
    ).validate()
