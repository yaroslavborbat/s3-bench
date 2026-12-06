import argparse
import shutil
import platform
import os
from pathlib import Path

from reporting.common import checksum, dump, identifier, load, resolve_run


def report(run):
    from reporting.metrics import analyze_run
    from reporting.plots import render
    from reporting.documents import write_report

    manifest = load(run / "manifest.json")
    rows = analyze_run(run)
    if not rows:
        raise ValueError("No supported Warp JSON aggregates recorded for this run")
    covered = {
        (r["backend"], r["scenario"])
        for r in rows
        if r["status"] in ["measured", "insufficient_samples"]
    }
    missing = [
        p for p in manifest["expected"] if (p["backend"], p["scenario"]) not in covered
    ]
    import matplotlib
    import zstandard

    generator = {
        "python": platform.python_version(),
        "matplotlib": matplotlib.__version__,
        "zstandard": zstandard.__version__,
        "warp_image": os.environ.get("REPORT_WARP_IMAGE"),
        "source_sha256": {
            p.name: checksum(p) for p in Path(__file__).parent.glob("*.py")
        },
    }
    dump(
        run / "summary.json",
        {
            "schema_version": 1,
            "run_id": manifest["run_id"],
            "missing": missing,
            "complete": not missing,
            "measurements": rows,
            "report_generator": generator,
        },
    )
    links = render(run, rows, manifest)
    write_report(run, manifest, rows, links, missing)
    inventory = {
        str(p.relative_to(run)): checksum(p)
        for p in sorted(run.rglob("*"))
        if p.is_file() and p.name != "checksums.json"
    }
    dump(run / "checksums.json", inventory)
    print(
        f"Report: {run}/README.md ({len(rows)} operation summaries; {len(missing)} missing/failed pairs)"
    )


def publish(run, root, name, allow_partial):
    from reporting.documents import write_index

    if not (run / "summary.json").is_file():
        raise ValueError("Generate a report first: make report")
    summary = load(run / "summary.json")
    if not summary["complete"] and not allow_partial:
        raise ValueError(
            "Incomplete run; review missing/failed cases or explicitly use ALLOW_PARTIAL=1"
        )
    inventory = load(run / "checksums.json")
    actual = {
        str(p.relative_to(run))
        for p in run.rglob("*")
        if p.is_file() and p.name != "checksums.json"
    }
    if actual != set(inventory):
        raise ValueError(
            "Run files changed after report generation; regenerate the report"
        )
    for relative, expected in inventory.items():
        source = run / relative
        if (
            not source.resolve().is_relative_to(run.resolve())
            or checksum(source) != expected
        ):
            raise ValueError(f"Artifact changed after report generation: {relative}")
    destination = root / identifier(name or run.name)
    if destination.exists():
        raise ValueError(f"Publication already exists: {destination.name}")
    root.mkdir(exist_ok=True, parents=True)
    shutil.copytree(run, destination)
    write_index(root)
    print(f"Published locally: {destination}/README.md (no commit/push performed)")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--out-root", default="/out")
    p.add_argument("--published-root", default="/published")
    sub = p.add_subparsers(dest="command", required=True)
    for name in ["report", "publish"]:
        c = sub.add_parser(name)
        c.add_argument("--run", default="")
        if name == "publish":
            c.add_argument("--name", default="")
            c.add_argument("--allow-partial", action="store_true")
    args = p.parse_args()
    try:
        run = resolve_run(args.out_root, args.run)
        if args.command == "report":
            report(run)
        else:
            publish(run, Path(args.published_root), args.name, args.allow_partial)
    except (ValueError, OSError, KeyError) as exc:
        p.exit(2, f"{exc}\n")


if __name__ == "__main__":
    main()
