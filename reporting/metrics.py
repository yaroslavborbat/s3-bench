import json
import re
import subprocess
from pathlib import Path

import zstandard


def read_warp(path):
    with Path(path).open("rb") as raw:
        with zstandard.ZstdDecompressor().stream_reader(raw) as stream:
            data = json.load(stream)
    if not isinstance(data.get("by_op_type"), dict):
        raise ValueError(f"Unsupported Warp aggregate: {Path(path).name}")
    return data


def latency_summary(text):
    """Use Warp's own aggregation, never average time-window percentiles."""
    result, op = {}, None
    pattern = r"Avg: ([\d.]+)(ns|µs|us|ms|s), 50%: ([\d.]+)(ns|µs|us|ms|s), 90%: ([\d.]+)(ns|µs|us|ms|s), 99%: ([\d.]+)(ns|µs|us|ms|s)"
    factors = {"ns": 1e-6, "us": 0.001, "µs": 0.001, "ms": 1, "s": 1000}
    for line in text.splitlines():
        header = re.search(r"Report: (\w+)", line)
        if header:
            op = header.group(1).upper()
        if op and "* Reqs:" in line:
            values = re.search(pattern, line)
            if not values:
                raise ValueError("Unrecognized Warp latency summary format")
            groups = values.groups()
            result[op] = dict(
                zip(
                    ["avg_ms", "p50_ms", "p90_ms", "p99_ms"],
                    [float(groups[i]) * factors[groups[i + 1]] for i in range(0, 8, 2)],
                )
            )
    return result


def extract(data, record, latencies):
    result = []
    requested = record["parameters"]["op"].upper()
    wanted = list(data["by_op_type"]) if requested == "MIXED" else [requested]
    for op in wanted:
        if op not in data["by_op_type"]:
            continue
        stats = data["by_op_type"][op]
        throughput = stats.get("throughput", {})
        seconds = throughput.get("measure_duration_millis", 0) / 1000
        status = "measured" if seconds > 0 else "insufficient_samples"
        if record.get("status") != "completed":
            status = "execution_failed"
        errors = stats.get("total_errors", 0)
        if errors:
            status = "errors"
        segments = throughput.get("segmented", {}).get("segments", [])
        row = dict(
            backend=record["backend"],
            scenario=record["scenario"],
            operation=op,
            status=status,
            started_at=stats.get("start_time"),
            finished_at=stats.get("end_time"),
            total_requests=stats.get("total_requests", 0),
            total_objects=stats.get("total_objects", 0),
            errors=errors,
            measured_seconds=seconds,
            parameters=record["parameters"],
            objects_per_second=(
                throughput.get("objects", 0) / seconds if seconds else None
            ),
            requests_per_second=throughput.get("ops", 0) / seconds if seconds else None,
            mib_per_second=(
                throughput.get("bytes", 0) / seconds / 2**20 if seconds else None
            ),
            latency=latencies.get(op) if status == "measured" else None,
            segments=segments,
            artifact=record["artifact"],
            log=record.get("log"),
        )
        result.append(row)
    return result


def analyze_run(run):
    rows = []
    analysis_dir = run / "analysis"
    analysis_dir.mkdir(exist_ok=True)
    for path in sorted((run / "records").glob("*.json")):
        record = json.loads(path.read_text())
        artifacts = record.get("artifacts", [])
        selected = [a for a in artifacts if a.endswith(".json.zst")]
        if len(selected) != 1:
            continue
        record["artifact"] = selected[0]
        source = run / selected[0]
        if not source.resolve().is_relative_to(run.resolve()):
            raise ValueError("Artifact outside run directory")
        process = subprocess.run(
            ["warp", "analyze", str(source)], capture_output=True, text=True, timeout=60
        )
        if process.returncode:
            raise ValueError(
                f"Warp could not analyze {source.name}: {process.stderr[:200]}"
            )
        (analysis_dir / (path.stem + ".txt")).write_text(process.stdout)
        rows += extract(read_warp(source), record, latency_summary(process.stdout))
    return rows
