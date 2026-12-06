"""Host-side collection without executing image entrypoints or application binaries."""

import json
import os
import platform
import subprocess
from pathlib import Path

from reporting.common import checksum, now

BACKEND_LABEL = "io.s3-bench.backend"
OCI_LABELS = (
    "org.opencontainers.image.version",
    "org.opencontainers.image.revision",
    "org.opencontainers.image.source",
    "org.opencontainers.image.created",
)


def command(args, cwd=None):
    try:
        process = subprocess.run(
            args, cwd=cwd, capture_output=True, text=True, timeout=20
        )
        return process.stdout.strip() if process.returncode == 0 else None
    except (OSError, subprocess.TimeoutExpired):
        return None


def compose(root):
    args = ["docker", "compose", "--env-file", str(root / "images.env")]
    if (root / ".env").exists():
        args += ["--env-file", str(root / ".env")]
    return args + ["-f", str(root / "compose.yaml")]


def compose_config(root):
    raw = command(compose(root) + ["--profile", "*", "config", "--format", "json"])
    if raw is None:
        raise ValueError("Cannot resolve Compose configuration for image metadata")
    return json.loads(raw)


def backend_names(config):
    return sorted(
        name
        for name, service in config["services"].items()
        if str(service.get("labels", {}).get(BACKEND_LABEL, "")).lower() == "true"
    )


def build_recipe(root, service):
    build = service.get("build")
    if not build:
        return None
    if isinstance(build, str):
        build = {"context": build}
    context = Path(build.get("context", root))
    if not context.is_absolute():
        context = root / context
    dockerfile = context / build.get("dockerfile", "Dockerfile")
    # Build arguments can contain credentials. Retain the recipe and its hash only.
    return {
        "dockerfile": os.path.relpath(dockerfile, root),
        "dockerfile_sha256": checksum(dockerfile) if dockerfile.is_file() else None,
    }


def configured_versions(root, config, names):
    result = {}
    for name in dict.fromkeys([*names, "warp", "reporter"]):
        service = config["services"].get(name)
        if service is None:
            continue
        result[name] = {
            "image": service.get("image"),
            "build": build_recipe(root, service),
        }
        if name == "warp":
            result[name]["client_settings"] = {
                key: value
                for key, value in service.get("environment", {}).items()
                if key in ["WARP_REGION", "WARP_TLS"]
            }
    return result


def image_metadata(reference):
    raw = command(["docker", "image", "inspect", reference])
    if raw is None:
        return {"status": "image_inspection_unavailable"}
    image = json.loads(raw)[0]
    labels = image.get("Config", {}).get("Labels") or {}
    return {
        "status": "observed",
        "image_id": image["Id"],
        "repo_digests": image.get("RepoDigests") or [],
        "oci_labels": {key: labels[key] for key in OCI_LABELS if key in labels},
    }


def capture(root, backends=None):
    config = compose_config(root)
    names = list(backends) if backends is not None else backend_names(config)
    cpu = platform.processor()
    if Path("/proc/cpuinfo").exists():
        for line in Path("/proc/cpuinfo").read_text().splitlines():
            if line.startswith("model name"):
                cpu = line.split(":", 1)[1].strip()
                break
    memory = None
    if Path("/proc/meminfo").exists():
        for line in Path("/proc/meminfo").read_text().splitlines():
            if line.startswith("MemTotal:"):
                memory = int(line.split()[1]) * 1024
    environment = {
        "captured_at": now(),
        "timing": "before_run",
        "os": platform.system(),
        "kernel": platform.release(),
        "architecture": platform.machine(),
        "cpu_model": cpu,
        "logical_cpus": os.cpu_count(),
        "memory_bytes": memory,
        "storage_notes": "Unknown: physical disk layout, cache state, fsync guarantees and background load were not captured.",
        "git_commit": command(["git", "rev-parse", "HEAD"], root),
        "git_dirty": bool(command(["git", "status", "--porcelain"], root)),
        "docker_version": command(
            ["docker", "version", "--format", "{{.Server.Version}}"]
        ),
        "compose_version": command(["docker", "compose", "version", "--short"]),
    }
    observed = {}
    for name in names:
        if name not in config["services"]:
            observed[name] = {"status": "external_endpoint"}
            continue
        ids = command(compose(root) + ["--profile", "*", "ps", "-q", name])
        if not ids:
            observed[name] = {"status": "not_observed"}
            continue
        raw = command(["docker", "inspect", ids.splitlines()[0]])
        if raw is None:
            observed[name] = {"status": "inspection_unavailable"}
            continue
        container = json.loads(raw)[0]
        host = container.get("HostConfig", {})
        image_id = container["Image"]
        # Inspect the container's actual image ID, not a possibly reassigned tag.
        observed[name] = {
            **image_metadata(image_id),
            "image_id": image_id,
            "image_reference": container.get("Config", {}).get("Image"),
            "memory_limit_bytes": host.get("Memory"),
            "nano_cpus": host.get("NanoCpus"),
            "mounts": [
                {
                    "type": mount["Type"],
                    "destination": mount["Destination"],
                    "volume_name": mount.get("Name"),
                }
                for mount in container.get("Mounts", [])
            ],
            "storage_driver": container.get("GraphDriver", {}).get("Name"),
        }
    configured = configured_versions(root, config, names)
    tools = {}
    warp_reference = configured.get("warp", {}).get("image")
    if warp_reference:
        tools["warp"] = {
            **image_metadata(warp_reference),
            "image_reference": warp_reference,
            "observation": "Configured client image inspected; no tool container was executed.",
        }
    return {
        "backends": names,
        "environment": environment,
        "configured_versions": configured,
        "observed_backends": observed,
        "observed_tools": tools,
    }
