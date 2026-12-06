import json
import tempfile
import os
import io
import unittest
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace

from reporting.cli import publish
from reporting.common import checksum, dump, identifier
from reporting.metrics import extract, latency_summary


class ReportingTests(unittest.TestCase):
    def test_warp_percentiles_and_units(self):
        value = latency_summary(
            "Report: PUT\n * Reqs: Avg: 2.0ms, 50%: 1.0ms, 90%: 3.0ms, 99%: 1.2s, Fastest: 1ms"
        )
        self.assertEqual(value["PUT"]["p99_ms"], 1200)
        with self.assertRaises(ValueError):
            latency_summary("Report: PUT\n * Reqs: incompatible output")

    def test_batch_object_rate_is_not_request_rate(self):
        record = {
            "backend": "minio",
            "scenario": "delete-batch",
            "status": "completed",
            "parameters": {"op": "delete"},
            "artifact": "warp/data.json.zst",
        }
        data = {
            "by_op_type": {
                "DELETE": {
                    "total_requests": 10,
                    "total_objects": 1000,
                    "throughput": {
                        "measure_duration_millis": 2000,
                        "objects": 1000,
                        "ops": 10,
                        "bytes": 0,
                    },
                }
            }
        }
        row = extract(data, record, {})[0]
        self.assertEqual(row["objects_per_second"], 500)
        self.assertEqual(row["requests_per_second"], 5)

    def test_insufficient_data_is_not_zero_speed_or_latency(self):
        record = {
            "backend": "minio",
            "scenario": "delete-batch",
            "status": "completed",
            "parameters": {"op": "delete"},
            "artifact": "warp/data.json.zst",
        }
        row = extract(
            {"by_op_type": {"DELETE": {"total_requests": 10, "throughput": {}}}},
            record,
            {"DELETE": {"p99_ms": 0}},
        )[0]
        self.assertEqual(row["status"], "insufficient_samples")
        self.assertIsNone(row["objects_per_second"])
        self.assertIsNone(row["latency"])

    def test_preparation_put_is_excluded(self):
        record = {
            "backend": "minio",
            "scenario": "get-small",
            "status": "completed",
            "parameters": {"op": "get"},
            "artifact": "warp/data.json.zst",
        }
        rows = extract({"by_op_type": {"PUT": {}, "GET": {}}}, record, {})
        self.assertEqual([r["operation"] for r in rows], ["GET"])

    def test_publication_is_immutable_and_requires_matching_checksums(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            run = root / "run"
            run.mkdir()
            dump(
                run / "manifest.json",
                {"origin": {"type": "native"}, "expected": []},
            )
            dump(run / "summary.json", {"complete": True})
            dump(
                run / "checksums.json",
                {
                    "manifest.json": checksum(run / "manifest.json"),
                    "summary.json": checksum(run / "summary.json"),
                },
            )
            published = root / "results"
            publish(run, published, "first", False)
            with self.assertRaises(ValueError):
                publish(run, published, "first", False)
            (run / "summary.json").write_text('{"complete": true, "changed": true}')
            with self.assertRaisesRegex(ValueError, "changed"):
                publish(run, published, "second", False)

    def test_partial_run_requires_explicit_opt_in(self):
        with tempfile.TemporaryDirectory() as tmp:
            run = Path(tmp) / "run"
            run.mkdir()
            dump(run / "summary.json", {"complete": False})
            with self.assertRaisesRegex(ValueError, "Incomplete"):
                publish(run, Path(tmp) / "results", "partial", False)

    def test_path_traversal_is_rejected(self):
        for value in ["../bad", "/tmp/bad", "", "a/b"]:
            with self.assertRaises(ValueError):
                identifier(value)

    def test_native_run_groups_backends_and_exec_failure_is_recorded(self):
        from scripts import run as runner

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "compose").mkdir()
            (root / "minio").mkdir()
            (root / "scenarios.tsv").write_text("put-small put 4KiB 1 30s 0 1\n")
            for name in ["images.env", "compose.yaml", "Makefile", "minio/Dockerfile"]:
                (root / name).write_text("fixture\n")
            with patch.object(runner, "ROOT", root), patch.object(
                runner, "capture", return_value={}
            ):
                runner.new_run(
                    SimpleNamespace(
                        run="native-test", cases="", backends="rustfs minio"
                    )
                )
                manifest = json.loads(
                    (root / "_out/native-test/manifest.json").read_text()
                )
                self.assertEqual(len(manifest["expected"]), 2)
                stub = root / "fake-compose"
                stub.write_text("#!/bin/sh\ncat >/dev/null\nexit 7\n")
                stub.chmod(0o755)
                args = SimpleNamespace(
                    run="native-test",
                    backend="rustfs",
                    case="put-small",
                    op="put",
                    size="4KiB",
                    concurrent="1",
                    duration="30s",
                    objects="0",
                    batch="1",
                    endpoint="rustfs:9000",
                    bucket="disposable",
                    extra="--session-token=secret-value",
                )
                with patch.object(runner, "compose", return_value=[str(stub)]):
                    self.assertEqual(runner.execute(args), 7)
                record = json.loads(
                    (
                        root / "_out/native-test/records/rustfs-put-small.json"
                    ).read_text()
                )
                self.assertEqual(record["status"], "failed")
                self.assertNotIn("secret-value", json.dumps(record))

    def test_make_dry_run_does_not_create_runs_or_contact_docker(self):
        from scripts import run as runner

        with patch.dict(os.environ, {"MAKEFLAGS": "n -- RUN=ignored"}), patch(
            "sys.argv", ["run.py", "new", "--backends", "rustfs"]
        ), patch.object(runner, "new_run") as new, patch(
            "sys.stdout", new_callable=io.StringIO
        ):
            self.assertEqual(runner.main(), 0)
            new.assert_not_called()


if __name__ == "__main__":
    unittest.main()
