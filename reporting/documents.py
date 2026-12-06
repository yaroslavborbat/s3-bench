import json


def number(value):
    return "—" if value is None else f"{value:,.2f}"


def write_report(run, manifest, rows, links, missing):
    env = manifest.get("environment", {})
    text = [
        f"# S3 benchmark: {manifest['run_id']}",
        "",
        "**Recorded benchmark run.**",
        "",
        manifest["origin"]["note"],
        "",
        "![Selected benchmark comparisons](charts/overview.svg)",
        "",
        "## Scope and reproducibility",
        "",
        f"- Expected backend/scenario pairs: {len(manifest['expected'])}; missing or failed: {len(missing)}.",
        "- This is one local run, not a universal ranking or a repeated-trial confidence interval.",
        "- Small prepared GET pools may be cached; these are not cold-disk read benchmarks.",
        "- Filesystem durability/fsync guarantees and background activity were not verified.",
        "- COPY is not covered by this Warp suite.",
        "- LIST counts listed objects; DELETE counts deleted objects. Requests/s is shown separately.",
        "- N/A means insufficient samples or a missing measurement, never zero throughput.",
        "- Request counts are included; tail percentiles from very small samples are not robust estimates.",
        "- Latencies come from the pinned Warp analyzer, rounded by Warp; percentiles were not averaged by this reporter.",
        "- Mixed operation rates share a concurrency budget; they are not independent maximum throughputs.",
        "",
        "## Container images",
        "",
        "| Backend | Configured reference / build recipe | Observed image | OCI version / revision |",
        "| --- | --- | --- | --- |",
    ]
    for backend in sorted({p["backend"] for p in manifest["expected"]}):
        configured = manifest.get("configured_versions", {}).get(backend, {})
        observed = manifest.get("observed_backends", {}).get(backend, {})
        recipe = configured.get("build") or {}
        expected = configured.get("image") or recipe.get("dockerfile") or "Unknown"
        reference = (
            observed.get("image_reference")
            or next(iter(observed.get("repo_digests", [])), None)
            or observed.get("image_id")
            or "Unknown"
        )
        labels = observed.get("oci_labels", {})
        version = labels.get("org.opencontainers.image.version", "Not provided")
        revision = labels.get("org.opencontainers.image.revision")
        if revision:
            version += " / " + revision
        text.append(f"| {backend} | `{expected}` | `{reference}` | {version} |")
    text += [
        "",
        "**Configured references and observed images are distinct evidence.** Observed image IDs come from running containers; tags may have changed since container creation.",
        "",
        "Full image IDs, RepoDigests, available OCI version/revision labels, build recipe hashes, runtime limits, and capture timestamps are in [manifest.json](manifest.json). Labels are optional and are not substituted for image identity.",
        "",
        "## Environment",
        "",
        f"- CPU: {env.get('cpu_model', 'Unknown')}; logical CPUs: {env.get('logical_cpus', 'Unknown')}.",
        f"- RAM: {number(env.get('memory_bytes') / 2**30 if env.get('memory_bytes') else None)} GiB.",
        f"- OS/kernel: {env.get('os', 'Unknown')} / {env.get('kernel', 'Unknown')}; architecture: {env.get('architecture', 'Unknown')}.",
        f"- Docker: {env.get('docker_version') or 'Unknown'}; Compose: {env.get('compose_version') or 'Unknown'}.",
        f"- Environment captured: {env.get('captured_at', 'Unknown')} ({env.get('timing', 'unknown')}).",
        f"- {env.get('storage_notes', 'Disk/cache/durability details unknown.')}",
        "",
        "## Measurements",
        "",
        "| Scenario / operation | Backend | Status | Objects/s | Requests/s | MiB/s | p50 ms | p90 ms | p99 ms | Requests | Errors |",
        "| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for row in rows:
        measured = row["status"] == "measured"
        lat = row.get("latency") or {}
        fields = [
            number(row.get(k)) if measured else "—"
            for k in ["objects_per_second", "requests_per_second", "mib_per_second"]
        ]
        fields += [number(lat.get(k)) for k in ["p50_ms", "p90_ms", "p99_ms"]]
        text.append(
            f"| {row['scenario']} / {row['operation']} | {row['backend']} | {row['status']} | "
            + " | ".join(fields)
            + f" | {row['total_requests']} | {row['errors']} |"
        )
    if missing:
        text += ["", "## Missing or failed executions", ""]
        text += [f"- {p['backend']} / {p['scenario']}" for p in missing]
    text += ["", "## Charts by scenario", ""]
    for (case, op), files in links.items():
        text += [f"### {case} / {op}", ""]
        text += [f"![{filename}](charts/{filename})" for filename in files]
        text += [""]
    text += [
        "## Evidence",
        "",
        "- [Machine-readable measurements](summary.json)",
        "- [SHA-256 inventory](checksums.json)",
        "- [Run manifest](manifest.json)",
        "- [Scenario snapshot](snapshot/scenarios.tsv)",
        "- [Image snapshot](snapshot/images.env)",
        "- Original Warp `.json.zst` aggregates: `warp/` (not per-request raw CSV).",
        "- Original console logs: `logs/`; regenerated Warp analysis: `analysis/`.",
        "- Early/insufficient DELETE runs remain in evidence, excluded from speed and percentile charts.",
        "",
    ]
    (run / "README.md").write_text("\n".join(text))


def write_index(root):
    lines = [
        "# Published benchmark runs",
        "",
        "Each report includes versions, environment limitations, source aggregates, checksums, and SVG charts.",
        "",
        "| Publication | Measurement origin | Backend/scenario pairs |",
        "| --- | --- | ---: |",
    ]
    for path in sorted(root.iterdir(), reverse=True):
        if path.is_dir() and (path / "manifest.json").exists():
            m = json.loads((path / "manifest.json").read_text())
            lines.append(
                f"| [{path.name}]({path.name}/README.md) | {m['origin']['type']} | {len(m['expected'])} |"
            )
    (root / "README.md").write_text("\n".join(lines) + "\n")
