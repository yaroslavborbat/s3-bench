#!/usr/bin/env python3
"""Create run snapshots and execute Warp without shell interpolation."""

import argparse
import os
import shutil
import shlex
import subprocess
import sys
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from reporting.capture import capture, compose
from reporting.common import dump, identifier, load, now, scenarios

ROOT = Path(__file__).resolve().parents[1]


def new_run(args):
    run_id = identifier(
        args.run
        or now().replace(":", "").replace("+0000", "Z")[:19]
        + "-"
        + uuid.uuid4().hex[:6]
    )
    destination = ROOT / "_out" / run_id
    if destination.exists():
        raise ValueError(f"Run already exists: {run_id}")
    selected = args.cases.split()
    catalog = scenarios(ROOT / "scenarios.tsv")
    if selected and selected != ["manual"]:
        unknown = set(selected) - {s["name"] for s in catalog}
        if unknown:
            raise ValueError(f"Unknown scenarios: {sorted(unknown)}")
        catalog = [s for s in catalog if s["name"] in selected]
    if selected == ["manual"]:
        catalog = [{"name": "manual", "parameters": "recorded per execution"}]
    backends = args.backends.split()
    (destination / "warp").mkdir(parents=True)
    (destination / "logs").mkdir()
    (destination / "records").mkdir()
    snapshot = destination / "snapshot"
    snapshot.mkdir()
    for name in [
        "scenarios.tsv",
        "images.env",
        "compose.yaml",
        "Makefile",
        "minio/Dockerfile",
    ]:
        out = snapshot / name
        out.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / name, out)
    shutil.copytree(ROOT / "compose", snapshot / "compose")
    dump(
        destination / "manifest.json",
        {
            "schema_version": 1,
            "run_id": run_id,
            "created_at": now(),
            "origin": {
                "type": "native",
                "note": "Environment observed before execution; no credentials captured.",
            },
            "expected": [
                {"backend": b, "scenario": s["name"]} for b in backends for s in catalog
            ],
            "scenarios": catalog,
            **capture(ROOT, backends),
        },
    )
    (ROOT / "_out" / "latest").write_text(run_id + "\n")
    print(run_id)


def execute(args):
    run_id = identifier(args.run)
    directory = ROOT / "_out" / run_id
    load(directory / "manifest.json")
    name = identifier(args.case)
    backend = identifier(args.backend)
    record_path = directory / "records" / f"{backend}-{name}.json"
    if record_path.exists():
        raise ValueError(
            f"Scenario already recorded: {backend}/{name}; create a new run"
        )
    stem = f"{backend}-{name}-{args.op}-{args.size}-c{args.concurrent}"
    params = {
        k: getattr(args, k)
        for k in [
            "op",
            "size",
            "concurrent",
            "duration",
            "objects",
            "batch",
            "endpoint",
            "bucket",
        ]
    }
    extra = shlex.split(args.extra)
    redacted, hide_next = [], False
    for token in extra:
        if hide_next:
            redacted.append("<redacted>")
            hide_next = False
        elif token.split("=", 1)[0] in [
            "--access-key",
            "--secret-key",
            "--session-token",
            "--influxdb",
        ]:
            redacted.append(
                token.split("=", 1)[0] + ("=<redacted>" if "=" in token else "")
            )
            hide_next = "=" not in token
        else:
            redacted.append(token)
    params["extra_args"] = redacted
    record = {
        "backend": backend,
        "scenario": name,
        "parameters": params,
        "started_at": now(),
        "status": "running",
        "log": f"logs/{stem}.log",
    }
    dump(record_path, record)
    cmd = compose(ROOT) + [
        "--profile",
        "tools",
        "run",
        "--rm",
        "-T",
        "--user",
        f"{os.getuid()}:{os.getgid()}",
        "-e",
        f"WARP_HOST={args.endpoint}",
        "warp",
        args.op,
        f"--bucket={args.bucket}",
        f"--obj.size={args.size}",
        f"--concurrent={args.concurrent}",
        f"--duration={args.duration}",
        f"--benchdata=/out/{run_id}/warp/{stem}",
    ]
    if args.op != "put":
        cmd += [f"--objects={args.objects}"]
    if args.op == "delete":
        cmd += [f"--batch={args.batch}"]
    cmd += extra
    try:
        with (directory / record["log"]).open("w") as log:
            process = subprocess.Popen(
                cmd,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
            )
            try:
                for line in process.stdout:
                    print(line, end="", flush=True)
                    log.write(line)
                    log.flush()
                code = process.wait()
            except BaseException:
                process.terminate()
                process.wait()
                raise
            finally:
                process.stdout.close()
        record.update(status="completed" if code == 0 else "failed", exit_code=code)
    except BaseException:
        record.update(status="interrupted")
        raise
    finally:
        record["finished_at"] = now()
        record["artifacts"] = [
            str(p.relative_to(directory))
            for p in (directory / "warp").glob(stem + ".*")
        ]
        dump(record_path, record)
    return code


def main():
    p = argparse.ArgumentParser()
    commands = p.add_subparsers(dest="command", required=True)
    new = commands.add_parser("new")
    new.add_argument("--run", default="")
    new.add_argument("--backends", required=True)
    new.add_argument("--cases", default="")
    run = commands.add_parser("execute")
    for field in [
        "run",
        "backend",
        "case",
        "op",
        "size",
        "concurrent",
        "duration",
        "objects",
        "batch",
        "endpoint",
        "bucket",
    ]:
        run.add_argument("--" + field, required=True)
    run.add_argument("--extra", default="")
    args = p.parse_args()
    flags = shlex.split(os.environ.get("MAKEFLAGS", "").split(" -- ", 1)[0])
    dry_run = any(
        flag in ["--dry-run", "--just-print", "--recon"]
        or (not flag.startswith("--") and flag.lstrip("-").isalpha() and "n" in flag)
        for flag in flags
    )
    if dry_run:
        if args.command == "new":
            print("dry-run")
        else:
            print(f"Would {args.command}; no files or S3 operations performed")
        return 0
    try:
        return new_run(args) if args.command == "new" else execute(args)
    except (ValueError, OSError) as exc:
        p.exit(2, f"{exc}\n")


if __name__ == "__main__":
    sys.exit(main())
