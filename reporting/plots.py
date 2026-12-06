import hashlib
from datetime import datetime

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

COLORS = {
    "rustfs": "#d55e00",
    "seaweedfs": "#009e73",
    "versitygw": "#0072b2",
    "minio": "#cc79a7",
}


def configure():
    plt.rcParams.update(
        {
            "font.size": 10,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.titleweight": "bold",
            "svg.fonttype": "none",
            "svg.hashsalt": "s3-bench",
        }
    )


def color(backend):
    if backend in COLORS:
        return COLORS[backend]
    palette = ["#56b4e9", "#e69f00", "#009e73", "#cc79a7", "#0072b2"]
    return palette[
        int.from_bytes(hashlib.sha256(backend.encode()).digest()[:2]) % len(palette)
    ]


def bars(ax, rows, field, title, ylabel, backends):
    lookup = {r["backend"]: r for r in rows}
    values = []
    for i, backend in enumerate(backends):
        row = lookup.get(backend)
        value = row.get(field) if row and row["status"] == "measured" else None
        if value is None:
            ax.text(
                i,
                0.03,
                "N/A",
                transform=ax.get_xaxis_transform(),
                ha="center",
                color="#666666",
            )
            continue
        values.append(value)
        ax.bar(i, value, color=color(backend), width=0.65)
        ax.annotate(
            f"{value:,.2f}",
            (i, value),
            xytext=(0, 4),
            textcoords="offset points",
            ha="center",
            fontsize=9,
        )
    ax.set_xticks(range(len(backends)), backends)
    ax.set_xlim(-0.6, len(backends) - 0.4)
    ax.set_ylim(0, max(values, default=1) * 1.2 or 1)
    ax.set_title(title)
    ax.set_ylabel(ylabel)
    ax.grid(axis="y", alpha=0.18)
    ax.set_axisbelow(True)


def save(fig, path):
    fig.savefig(
        path,
        bbox_inches="tight",
        metadata={"Date": None, "Creator": "s3-bench / Matplotlib"},
    )
    plt.close(fig)


def render(run, rows, manifest):
    configure()
    backends = list(dict.fromkeys(pair["backend"] for pair in manifest["expected"]))
    directory = run / "charts"
    directory.mkdir(exist_ok=True)
    groups = {}
    for row in rows:
        groups.setdefault((row["scenario"], row["operation"]), []).append(row)
    featured = [
        (
            "put-small",
            "PUT",
            "objects_per_second",
            "PUT 4 KiB · concurrency 1",
            "Objects / second ↑",
        ),
        (
            "put-package-parallel",
            "PUT",
            "mib_per_second",
            "PUT 1 MiB · concurrency 8",
            "MiB / second ↑",
        ),
        (
            "get-large",
            "GET",
            "mib_per_second",
            "GET 16 MiB · concurrency 1",
            "MiB / second ↑",
        ),
        (
            "head-small",
            "STAT",
            "requests_per_second",
            "HEAD · concurrency 1",
            "Requests / second ↑",
        ),
    ]
    fig, axes = plt.subplots(2, 2, figsize=(12, 8), layout="constrained")
    fig.suptitle("S3 benchmark · single run comparison", fontsize=17)
    for ax, (case, op, field, title, ylabel) in zip(axes.flat, featured):
        bars(ax, groups.get((case, op), []), field, title, ylabel, backends)
    fig.supxlabel(
        f"Run: {manifest['run_id']} · Versions and limitations: accompanying report",
        fontsize=9,
    )
    fig.savefig(directory / "overview.png", dpi=140, bbox_inches="tight")
    save(fig, directory / "overview.svg")
    links = {}
    for (case, op), values in sorted(groups.items()):
        prefix = case + "-" + op.lower()
        params = values[0]["parameters"]
        concurrency = params.get("concurrency", params.get("concurrent"))
        title = f"{case} / {op} · {params['size']} · concurrency {concurrency}"
        paths = []
        metrics = [("objects_per_second", "Objects / second ↑", "rate")]
        if op in ["PUT", "GET"]:
            metrics.append(("mib_per_second", "MiB / second ↑", "throughput"))
        for field, ylabel, suffix in metrics:
            fig, ax = plt.subplots(figsize=(9, 4.5), layout="constrained")
            bars(ax, values, field, title, ylabel, backends)
            filename = prefix + "-" + suffix + ".svg"
            save(fig, directory / filename)
            paths.append(filename)
        fig, ax = plt.subplots(figsize=(9, 4.5), layout="constrained")
        for i, backend in enumerate(backends):
            row = next((r for r in values if r["backend"] == backend), None)
            latency = (
                row.get("latency") if row and row["status"] == "measured" else None
            )
            if not latency:
                ax.text(i, 0.03, "N/A", transform=ax.get_xaxis_transform(), ha="center")
                continue
            for j, (field, label, alpha) in enumerate(
                [("p50_ms", "p50", 0.45), ("p90_ms", "p90", 0.7), ("p99_ms", "p99", 1)]
            ):
                ax.bar(
                    i + (j - 1) * 0.23,
                    latency[field],
                    width=0.21,
                    color=color(backend),
                    alpha=alpha,
                    label=label if i == 0 else None,
                )
        ax.set_xticks(range(len(backends)), backends)
        ax.set_title(title + " · latency")
        ax.set_ylabel("Milliseconds ↓ · Warp summary precision")
        ax.grid(axis="y", alpha=0.18)
        from matplotlib.patches import Patch

        ax.legend(
            handles=[
                Patch(color="#555555", alpha=a, label=l)
                for l, a in [("p50", 0.45), ("p90", 0.7), ("p99", 1)]
            ]
        )
        filename = prefix + "-latency.svg"
        save(fig, directory / filename)
        paths.append(filename)
        fig, ax = plt.subplots(figsize=(10, 4.5), layout="constrained")
        for row in values:
            if row["status"] != "measured" or not row["segments"]:
                continue
            # Each series is aligned by its own first segment, not wall-clock start.
            segment = row["segments"]
            start = datetime.fromisoformat(segment[0]["start"].replace("Z", "+00:00"))
            seconds = [
                (
                    datetime.fromisoformat(s["start"].replace("Z", "+00:00")) - start
                ).total_seconds()
                for s in segment
            ]
            ax.plot(
                seconds,
                [s["obj_per_sec"] for s in segment],
                color=color(row["backend"]),
                label=row["backend"],
                linewidth=1.6,
            )
        ax.set_title(title + " · throughput over time")
        ax.set_xlabel("Seconds from first retained Warp segment")
        ax.set_ylabel("Objects / second ↑")
        ax.grid(alpha=0.18)
        if ax.lines:
            ax.legend()
        else:
            ax.text(
                0.5, 0.5, "Insufficient samples", transform=ax.transAxes, ha="center"
            )
        filename = prefix + "-timeline.svg"
        save(fig, directory / filename)
        paths.append(filename)
        links[(case, op)] = paths
    return links
