"""Working source snapshot overlay for a fresh clone; includes the registered base."""

import argparse
import json
import subprocess
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from adaptive_rag.annotation32.common import save_json  # noqa: E402
from adaptive_rag.data.io import file_hash  # noqa: E402


def export_source(output):
    if output.exists():
        raise ValueError("Choose a fresh source archive path")
    names = set()
    for cmd in (
        ["git", "ls-files", "--cached", "-z"],
        ["git", "ls-files", "--others", "--exclude-standard", "-z"],
    ):
        names.update(n for n in subprocess.check_output(cmd).decode("utf-8").split("\0") if n)
    roots = {".gitignore", ".gitattributes", ".env.example", "AGENTS.md", "Makefile", "README.md"}
    roots.update({"pyproject.toml", "uv.lock", ".python-version"})
    selected = []
    for name in sorted(names):
        p = Path(name)
        if (
            p.is_file()
            and not p.is_symlink()
            and (
                name in roots
                or name.startswith(
                    (
                        "src/",
                        "tests/",
                        "scripts/",
                        "configs/",
                        "requirements/",
                        "docs/",
                        "oracl/",
                        "data/fixtures/",
                        ".agents/skills/",
                    )
                )
            )
        ):
            if (
                p.suffix in (".py", ".ps1", ".json", ".yaml", ".md", ".txt", ".csv", ".jsonl")
                or name in roots
            ):
                selected.append(p)
    entries = {p.as_posix(): {"sha256": file_hash(p), "bytes": p.stat().st_size} for p in selected}
    output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as z:
        for p in selected:
            z.write(p, p.as_posix())
        z.writestr(
            "docs/annotation/stage32/SOURCE_OVERLAY_MANIFEST.json",
            json.dumps({"files": entries}, ensure_ascii=False, indent=2).encode("utf-8"),
        )
    result = {
        "archive": output.as_posix(),
        "archive_sha256": file_hash(output),
        "archive_bytes": output.stat().st_size,
        "files": len(entries),
        "git_revision": subprocess.check_output(["git", "rev-parse", "HEAD"]).decode().strip(),
        "files_sha256": entries,
        "apply_only_to_fresh_clone": True,
    }
    save_json(output.with_suffix(".manifest.json"), result)
    print(json.dumps({k: v for k, v in result.items() if k != "files_sha256"}, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    export_source(parser.parse_args().output)
