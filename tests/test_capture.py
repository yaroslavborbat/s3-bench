import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from reporting.capture import backend_names, capture, configured_versions


class ImageCaptureTests(unittest.TestCase):
    def test_backend_discovery_uses_compose_labels(self):
        config = {
            "services": {
                "custom-s3": {"labels": {"io.s3-bench.backend": "true"}},
                "helper": {"profiles": ["not-tools"]},
                "disabled": {"labels": {"io.s3-bench.backend": "false"}},
            }
        }
        self.assertEqual(backend_names(config), ["custom-s3"])

    def test_container_identity_wins_over_configured_tag_without_executing_binaries(
        self,
    ):
        config = {
            "services": {
                "custom-s3": {
                    "image": "example/store:new-tag",
                    "labels": {"io.s3-bench.backend": "true"},
                },
                "warp": {
                    "image": "example/warp@sha256:pinned",
                    "environment": {
                        "WARP_REGION": "test-region",
                        "WARP_SECRET_KEY": "secret-value",
                    },
                },
            }
        }
        container = {
            "Image": "sha256:running-image",
            "Config": {
                "Image": "example/store:old-tag",
                "Env": ["SECRET=secret-value"],
            },
        }
        image = {
            "Id": "sha256:running-image",
            "RepoDigests": [],
            "Config": {
                "Labels": {
                    "org.opencontainers.image.version": "1.2.3",
                    "org.opencontainers.image.revision": "commit",
                    "private-label": "secret-value",
                }
            },
        }
        calls = []

        def fake_command(args, cwd=None):
            calls.append(args)
            if args[:2] in [["docker", "exec"], ["docker", "run"]]:
                self.fail(
                    "Metadata capture must not execute a container or application"
                )
            if "config" in args and "--format" in args:
                return json.dumps(config)
            if "ps" in args:
                return "container-id"
            if args == ["docker", "inspect", "container-id"]:
                return json.dumps([container])
            if args[:3] == ["docker", "image", "inspect"]:
                return json.dumps([image])
            return None

        with tempfile.TemporaryDirectory() as tmp, patch(
            "reporting.capture.command", side_effect=fake_command
        ):
            value = capture(Path(tmp))
        observed = value["observed_backends"]["custom-s3"]
        self.assertEqual(observed["image_id"], "sha256:running-image")
        self.assertEqual(observed["image_reference"], "example/store:old-tag")
        self.assertEqual(
            observed["oci_labels"]["org.opencontainers.image.version"], "1.2.3"
        )
        self.assertEqual(observed["repo_digests"], [])
        self.assertIn(["docker", "image", "inspect", "sha256:running-image"], calls)
        self.assertNotIn(["docker", "image", "inspect", "example/store:new-tag"], calls)
        self.assertNotIn("secret-value", json.dumps(value))
        self.assertNotIn("version_output", json.dumps(value))

    def test_generic_build_recipe_hash_excludes_build_arguments(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "build").mkdir()
            (root / "build/Customfile").write_text("FROM scratch\n")
            config = {
                "services": {
                    "custom-s3": {
                        "build": {
                            "context": "build",
                            "dockerfile": "Customfile",
                            "args": {"TOKEN": "secret-value"},
                        }
                    }
                }
            }
            value = configured_versions(root, config, ["custom-s3"])
        self.assertEqual(value["custom-s3"]["build"]["dockerfile"], "build/Customfile")
        self.assertEqual(len(value["custom-s3"]["build"]["dockerfile_sha256"]), 64)
        self.assertNotIn("secret-value", json.dumps(value))

    def test_charts_use_backends_from_manifest(self):
        from reporting.plots import render

        row = {
            "backend": "custom-s3",
            "scenario": "put-small",
            "operation": "PUT",
            "status": "measured",
            "objects_per_second": 10,
            "mib_per_second": 0.04,
            "requests_per_second": 10,
            "parameters": {"size": "4KiB", "concurrent": 1},
            "latency": {"p50_ms": 1, "p90_ms": 2, "p99_ms": 3},
            "segments": [{"start": "2026-12-06T15:00:00Z", "obj_per_sec": 10}],
        }
        manifest = {"run_id": "custom-run", "expected": [{"backend": "custom-s3"}]}
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            render(root, [row], manifest)
            overview = (root / "charts/overview.svg").read_text()
            self.assertIn("custom-s3", overview)
            self.assertNotIn("rustfs", overview)


if __name__ == "__main__":
    unittest.main()
