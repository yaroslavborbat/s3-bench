import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path


def now():
    return datetime.now(timezone.utc).isoformat()


def identifier(value):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,119}", value):
        raise ValueError(f"Invalid run/publication identifier: {value!r}")
    return value


def dump(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n")
    temporary.replace(path)


def load(path):
    return json.loads(Path(path).read_text())


def checksum(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def scenarios(path):
    result = []
    for line in Path(path).read_text().splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        name, op, size, concurrency, duration, objects, batch = line.split()
        result.append(
            dict(
                name=name,
                op=op,
                size=size,
                concurrency=int(concurrency),
                duration=duration,
                objects=int(objects),
                batch=int(batch),
            )
        )
    if len({s["name"] for s in result}) != len(result):
        raise ValueError("Duplicate scenario names")
    return result


def resolve_run(root, value):
    root = Path(root)
    if not value:
        value = (root / "latest").read_text().strip()
    path = root / identifier(value)
    if not (path / "manifest.json").is_file():
        raise ValueError(f"No manifest found for run: {value}")
    return path
