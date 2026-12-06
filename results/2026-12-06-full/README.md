# S3 benchmark: 2026-12-06T175159.6-c64a1c

**Recorded benchmark run.**

Environment observed before execution; no credentials captured.

![Selected benchmark comparisons](charts/overview.svg)

## Scope and reproducibility

- Expected backend/scenario pairs: 56; missing or failed: 0.
- This is one local run, not a universal ranking or a repeated-trial confidence interval.
- Small prepared GET pools may be cached; these are not cold-disk read benchmarks.
- Filesystem durability/fsync guarantees and background activity were not verified.
- COPY is not covered by this Warp suite.
- LIST counts listed objects; DELETE counts deleted objects. Requests/s is shown separately.
- N/A means insufficient samples or a missing measurement, never zero throughput.
- Request counts are included; tail percentiles from very small samples are not robust estimates.
- Latencies come from the pinned Warp analyzer, rounded by Warp; percentiles were not averaged by this reporter.
- Mixed operation rates share a concurrency budget; they are not independent maximum throughputs.

## Container images

| Backend | Configured reference / build recipe | Observed image | OCI version / revision |
| --- | --- | --- | --- |
| minio | `minio/Dockerfile` | `s3-bench-minio` | Not provided |
| rustfs | `rustfs/rustfs@sha256:69bd3c4d8d79b74723bfd68c9fbd9085155d4d4b44a5a136d87502f3075cc68c` | `rustfs/rustfs@sha256:69bd3c4d8d79b74723bfd68c9fbd9085155d4d4b44a5a136d87502f3075cc68c` | Not provided |
| seaweedfs | `chrislusf/seaweedfs@sha256:01e431db4f26c46be5c9a038e52931e7a067066b4d1fa3cbf08f720481f8466d` | `chrislusf/seaweedfs@sha256:01e431db4f26c46be5c9a038e52931e7a067066b4d1fa3cbf08f720481f8466d` | 4.56 / 604d3910123912cf3e0e4208b0bd38f117373fa7 |
| versitygw | `versity/versitygw@sha256:8319a530d08d537426e2f855bae5280709795dc73a3f0c347973ef915d6343c5` | `versity/versitygw@sha256:8319a530d08d537426e2f855bae5280709795dc73a3f0c347973ef915d6343c5` | v1.11.0 / e42ae7ab8107201e64e52ee024824e8cab3683b3 |

**Configured references and observed images are distinct evidence.** Observed image IDs come from running containers; tags may have changed since container creation.

Full image IDs, RepoDigests, available OCI version/revision labels, build recipe hashes, runtime limits, and capture timestamps are in [manifest.json](manifest.json). Labels are optional and are not substituted for image identity.

## Environment

- CPU: 12th Gen Intel(R) Core(TM) i7-12700H; logical CPUs: 20.
- RAM: 23.25 GiB.
- OS/kernel: Linux / 7.2.13-200.fc44.x86_64; architecture: x86_64.
- Docker: 29.9.2; Compose: 5.6.1.
- Environment captured: 2026-12-06T17:51:59.813280+00:00 (before_run).
- Unknown: physical disk layout, cache state, fsync guarantees and background load were not captured.

## Measurements

| Scenario / operation | Backend | Status | Objects/s | Requests/s | MiB/s | p50 ms | p90 ms | p99 ms | Requests | Errors |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| delete-batch / DELETE | minio | insufficient_samples | — | — | — | — | — | — | 100 | 0 |
| delete-single / DELETE | minio | measured | 807.77 | 807.67 | 0.00 | 1.20 | 1.50 | 2.00 | 5000 | 0 |
| get-large / GET | minio | measured | 45.52 | 45.52 | 728.29 | 20.90 | 25.90 | 33.80 | 1363 | 0 |
| get-package / GET | minio | measured | 355.47 | 355.48 | 355.47 | 3.00 | 3.60 | 4.50 | 10582 | 0 |
| get-small / GET | minio | measured | 839.26 | 839.26 | 3.28 | 1.30 | 1.70 | 2.90 | 25384 | 0 |
| head-small / STAT | minio | measured | 962.86 | 962.85 | 0.00 | 1.00 | 1.30 | 1.70 | 28844 | 0 |
| list-small / LIST | minio | measured | 7,958.06 | 7.96 | 0.00 | 123.60 | 130.70 | 161.30 | 240 | 0 |
| mixed-package / DELETE | minio | measured | 96.74 | 96.73 | 0.00 | 2.70 | 4.00 | 8.30 | 2902 | 0 |
| mixed-package / GET | minio | measured | 437.70 | 437.67 | 437.70 | 4.10 | 5.80 | 9.30 | 13055 | 0 |
| mixed-package / PUT | minio | measured | 145.65 | 145.67 | 145.65 | 44.50 | 50.30 | 71.20 | 4356 | 0 |
| mixed-package / STAT | minio | measured | 291.49 | 291.52 | 0.00 | 1.50 | 2.10 | 3.80 | 8705 | 0 |
| put-large / PUT | minio | measured | 7.14 | 7.15 | 114.26 | 135.20 | 149.30 | 196.10 | 216 | 0 |
| put-package-parallel / PUT | minio | measured | 212.08 | 212.11 | 212.08 | 36.80 | 45.90 | 57.10 | 6305 | 0 |
| put-package / PUT | minio | measured | 36.82 | 36.81 | 36.82 | 27.40 | 30.40 | 41.40 | 1086 | 0 |
| put-small-parallel / PUT | minio | measured | 601.58 | 601.63 | 2.35 | 12.90 | 13.70 | 22.10 | 18077 | 0 |
| put-small / PUT | minio | measured | 86.73 | 86.74 | 0.34 | 14.10 | 16.60 | 21.80 | 2573 | 0 |
| put-tiny / PUT | minio | measured | 54.22 | 54.22 | 0.01 | 17.10 | 17.60 | 25.40 | 1739 | 0 |
| delete-batch / DELETE | rustfs | measured | 61.38 | 0.59 | 0.00 | 1,573.00 | 1,893.70 | 1,893.70 | 19 | 0 |
| delete-single / DELETE | rustfs | measured | 10.18 | 10.19 | 0.00 | 91.70 | 129.10 | 178.00 | 304 | 0 |
| get-large / GET | rustfs | measured | 26.50 | 26.52 | 423.97 | 36.70 | 53.20 | 61.20 | 793 | 0 |
| get-package / GET | rustfs | measured | 197.12 | 197.11 | 197.12 | 4.70 | 6.30 | 8.80 | 5874 | 0 |
| get-small / GET | rustfs | measured | 804.80 | 804.81 | 3.14 | 1.20 | 1.90 | 3.10 | 23375 | 0 |
| head-small / STAT | rustfs | measured | 1,130.87 | 1,130.85 | 0.00 | 0.80 | 1.20 | 1.60 | 34364 | 0 |
| list-small / LIST | rustfs | measured | 10,101.46 | 10.07 | 0.00 | 96.40 | 109.30 | 150.70 | 297 | 0 |
| mixed-package / DELETE | rustfs | measured | 23.65 | 23.63 | 0.00 | 185.70 | 210.90 | 241.50 | 715 | 0 |
| mixed-package / GET | rustfs | measured | 107.21 | 107.15 | 107.21 | 5.80 | 7.80 | 11.10 | 3220 | 0 |
| mixed-package / PUT | rustfs | measured | 35.87 | 35.89 | 35.87 | 75.00 | 86.70 | 113.90 | 1071 | 0 |
| mixed-package / STAT | rustfs | measured | 71.78 | 71.78 | 0.00 | 1.20 | 1.60 | 2.80 | 2150 | 0 |
| put-large / PUT | rustfs | measured | 4.77 | 4.74 | 76.34 | 207.00 | 223.20 | 232.00 | 143 | 0 |
| put-package-parallel / PUT | rustfs | measured | 94.81 | 94.78 | 94.81 | 95.40 | 117.40 | 134.80 | 2813 | 0 |
| put-package / PUT | rustfs | measured | 18.92 | 18.93 | 18.92 | 54.50 | 62.80 | 73.70 | 560 | 0 |
| put-small-parallel / PUT | rustfs | measured | 120.95 | 121.04 | 0.47 | 74.10 | 82.60 | 117.20 | 3798 | 0 |
| put-small / PUT | rustfs | measured | 40.44 | 40.44 | 0.16 | 24.00 | 26.90 | 36.90 | 1210 | 0 |
| put-tiny / PUT | rustfs | measured | 41.74 | 41.74 | 0.01 | 23.20 | 24.90 | 34.10 | 1250 | 0 |
| delete-batch / DELETE | seaweedfs | measured | 494.94 | 4.94 | 0.00 | 206.90 | 213.90 | 219.30 | 100 | 0 |
| delete-single / DELETE | seaweedfs | measured | 336.17 | 336.17 | 0.00 | 3.00 | 3.60 | 5.00 | 5000 | 0 |
| get-large / GET | seaweedfs | measured | 46.94 | 46.93 | 751.08 | 20.60 | 23.90 | 30.60 | 1381 | 0 |
| get-package / GET | seaweedfs | measured | 292.76 | 292.74 | 292.76 | 3.30 | 4.20 | 5.30 | 8655 | 0 |
| get-small / GET | seaweedfs | measured | 598.83 | 598.81 | 2.34 | 1.70 | 2.20 | 2.80 | 17929 | 0 |
| head-small / STAT | seaweedfs | measured | 834.56 | 834.56 | 0.00 | 1.10 | 1.50 | 2.10 | 25129 | 0 |
| list-small / LIST | seaweedfs | measured | 11,679.00 | 11.70 | 0.00 | 86.80 | 95.80 | 109.50 | 349 | 0 |
| mixed-package / DELETE | seaweedfs | measured | 89.00 | 89.00 | 0.00 | 2.10 | 2.80 | 5.80 | 2667 | 0 |
| mixed-package / GET | seaweedfs | measured | 400.26 | 400.26 | 400.26 | 6.60 | 8.50 | 11.60 | 12016 | 0 |
| mixed-package / PUT | seaweedfs | measured | 133.55 | 133.52 | 133.55 | 33.70 | 38.10 | 45.90 | 4010 | 0 |
| mixed-package / STAT | seaweedfs | measured | 266.74 | 266.74 | 0.00 | 1.90 | 2.50 | 4.90 | 8016 | 0 |
| put-large / PUT | seaweedfs | measured | 5.06 | 5.04 | 80.96 | 192.60 | 216.10 | 244.20 | 153 | 0 |
| put-package-parallel / PUT | seaweedfs | measured | 247.16 | 247.11 | 247.16 | 30.50 | 35.60 | 52.60 | 7460 | 0 |
| put-package / PUT | seaweedfs | measured | 48.16 | 48.15 | 48.16 | 19.90 | 24.10 | 27.10 | 1441 | 0 |
| put-small-parallel / PUT | seaweedfs | measured | 1,621.15 | 1,621.19 | 6.33 | 5.20 | 7.00 | 10.60 | 47981 | 0 |
| put-small / PUT | seaweedfs | measured | 298.70 | 298.70 | 1.17 | 3.30 | 3.90 | 4.90 | 8933 | 0 |
| put-tiny / PUT | seaweedfs | measured | 286.26 | 286.26 | 0.07 | 3.40 | 4.00 | 5.30 | 8546 | 0 |
| delete-batch / DELETE | versitygw | insufficient_samples | — | — | — | — | — | — | 100 | 0 |
| delete-single / DELETE | versitygw | measured | 335.52 | 335.45 | 0.00 | 2.50 | 4.00 | 6.30 | 5000 | 0 |
| get-large / GET | versitygw | measured | 44.52 | 44.52 | 712.33 | 21.10 | 28.20 | 39.50 | 1307 | 0 |
| get-package / GET | versitygw | measured | 127.52 | 127.52 | 127.52 | 7.60 | 10.30 | 15.40 | 3862 | 0 |
| get-small / GET | versitygw | measured | 581.56 | 581.56 | 2.27 | 2.10 | 3.30 | 5.10 | 16877 | 0 |
| head-small / STAT | versitygw | measured | 220.51 | 220.52 | 0.00 | 4.30 | 6.30 | 12.90 | 6827 | 0 |
| list-small / LIST | versitygw | measured | 5,163.76 | 5.19 | 0.00 | 208.10 | 266.90 | 284.90 | 153 | 0 |
| mixed-package / DELETE | versitygw | measured | 135.00 | 135.00 | 0.00 | 2.50 | 4.70 | 8.60 | 4057 | 0 |
| mixed-package / GET | versitygw | measured | 605.51 | 605.44 | 605.51 | 4.50 | 7.20 | 12.70 | 18298 | 0 |
| mixed-package / PUT | versitygw | measured | 201.72 | 201.81 | 201.72 | 15.40 | 20.10 | 28.70 | 6098 | 0 |
| mixed-package / STAT | versitygw | measured | 403.93 | 403.93 | 0.00 | 2.30 | 4.30 | 8.30 | 12189 | 0 |
| put-large / PUT | versitygw | measured | 8.99 | 8.96 | 143.81 | 110.70 | 129.50 | 146.20 | 270 | 0 |
| put-package-parallel / PUT | versitygw | measured | 507.73 | 507.70 | 507.73 | 15.20 | 18.80 | 22.90 | 15276 | 0 |
| put-package / PUT | versitygw | measured | 96.85 | 96.85 | 96.85 | 9.90 | 11.50 | 13.80 | 2907 | 0 |
| put-small-parallel / PUT | versitygw | measured | 2,401.29 | 2,401.19 | 9.38 | 3.00 | 4.50 | 8.10 | 72316 | 0 |
| put-small / PUT | versitygw | measured | 441.60 | 441.59 | 1.73 | 2.20 | 2.60 | 3.60 | 13284 | 0 |
| put-tiny / PUT | versitygw | measured | 523.43 | 523.44 | 0.13 | 1.90 | 2.40 | 3.20 | 15502 | 0 |

## Charts by scenario

### delete-batch / DELETE

![delete-batch-delete-rate.svg](charts/delete-batch-delete-rate.svg)
![delete-batch-delete-latency.svg](charts/delete-batch-delete-latency.svg)
![delete-batch-delete-timeline.svg](charts/delete-batch-delete-timeline.svg)

### delete-single / DELETE

![delete-single-delete-rate.svg](charts/delete-single-delete-rate.svg)
![delete-single-delete-latency.svg](charts/delete-single-delete-latency.svg)
![delete-single-delete-timeline.svg](charts/delete-single-delete-timeline.svg)

### get-large / GET

![get-large-get-rate.svg](charts/get-large-get-rate.svg)
![get-large-get-throughput.svg](charts/get-large-get-throughput.svg)
![get-large-get-latency.svg](charts/get-large-get-latency.svg)
![get-large-get-timeline.svg](charts/get-large-get-timeline.svg)

### get-package / GET

![get-package-get-rate.svg](charts/get-package-get-rate.svg)
![get-package-get-throughput.svg](charts/get-package-get-throughput.svg)
![get-package-get-latency.svg](charts/get-package-get-latency.svg)
![get-package-get-timeline.svg](charts/get-package-get-timeline.svg)

### get-small / GET

![get-small-get-rate.svg](charts/get-small-get-rate.svg)
![get-small-get-throughput.svg](charts/get-small-get-throughput.svg)
![get-small-get-latency.svg](charts/get-small-get-latency.svg)
![get-small-get-timeline.svg](charts/get-small-get-timeline.svg)

### head-small / STAT

![head-small-stat-rate.svg](charts/head-small-stat-rate.svg)
![head-small-stat-latency.svg](charts/head-small-stat-latency.svg)
![head-small-stat-timeline.svg](charts/head-small-stat-timeline.svg)

### list-small / LIST

![list-small-list-rate.svg](charts/list-small-list-rate.svg)
![list-small-list-latency.svg](charts/list-small-list-latency.svg)
![list-small-list-timeline.svg](charts/list-small-list-timeline.svg)

### mixed-package / DELETE

![mixed-package-delete-rate.svg](charts/mixed-package-delete-rate.svg)
![mixed-package-delete-latency.svg](charts/mixed-package-delete-latency.svg)
![mixed-package-delete-timeline.svg](charts/mixed-package-delete-timeline.svg)

### mixed-package / GET

![mixed-package-get-rate.svg](charts/mixed-package-get-rate.svg)
![mixed-package-get-throughput.svg](charts/mixed-package-get-throughput.svg)
![mixed-package-get-latency.svg](charts/mixed-package-get-latency.svg)
![mixed-package-get-timeline.svg](charts/mixed-package-get-timeline.svg)

### mixed-package / PUT

![mixed-package-put-rate.svg](charts/mixed-package-put-rate.svg)
![mixed-package-put-throughput.svg](charts/mixed-package-put-throughput.svg)
![mixed-package-put-latency.svg](charts/mixed-package-put-latency.svg)
![mixed-package-put-timeline.svg](charts/mixed-package-put-timeline.svg)

### mixed-package / STAT

![mixed-package-stat-rate.svg](charts/mixed-package-stat-rate.svg)
![mixed-package-stat-latency.svg](charts/mixed-package-stat-latency.svg)
![mixed-package-stat-timeline.svg](charts/mixed-package-stat-timeline.svg)

### put-large / PUT

![put-large-put-rate.svg](charts/put-large-put-rate.svg)
![put-large-put-throughput.svg](charts/put-large-put-throughput.svg)
![put-large-put-latency.svg](charts/put-large-put-latency.svg)
![put-large-put-timeline.svg](charts/put-large-put-timeline.svg)

### put-package / PUT

![put-package-put-rate.svg](charts/put-package-put-rate.svg)
![put-package-put-throughput.svg](charts/put-package-put-throughput.svg)
![put-package-put-latency.svg](charts/put-package-put-latency.svg)
![put-package-put-timeline.svg](charts/put-package-put-timeline.svg)

### put-package-parallel / PUT

![put-package-parallel-put-rate.svg](charts/put-package-parallel-put-rate.svg)
![put-package-parallel-put-throughput.svg](charts/put-package-parallel-put-throughput.svg)
![put-package-parallel-put-latency.svg](charts/put-package-parallel-put-latency.svg)
![put-package-parallel-put-timeline.svg](charts/put-package-parallel-put-timeline.svg)

### put-small / PUT

![put-small-put-rate.svg](charts/put-small-put-rate.svg)
![put-small-put-throughput.svg](charts/put-small-put-throughput.svg)
![put-small-put-latency.svg](charts/put-small-put-latency.svg)
![put-small-put-timeline.svg](charts/put-small-put-timeline.svg)

### put-small-parallel / PUT

![put-small-parallel-put-rate.svg](charts/put-small-parallel-put-rate.svg)
![put-small-parallel-put-throughput.svg](charts/put-small-parallel-put-throughput.svg)
![put-small-parallel-put-latency.svg](charts/put-small-parallel-put-latency.svg)
![put-small-parallel-put-timeline.svg](charts/put-small-parallel-put-timeline.svg)

### put-tiny / PUT

![put-tiny-put-rate.svg](charts/put-tiny-put-rate.svg)
![put-tiny-put-throughput.svg](charts/put-tiny-put-throughput.svg)
![put-tiny-put-latency.svg](charts/put-tiny-put-latency.svg)
![put-tiny-put-timeline.svg](charts/put-tiny-put-timeline.svg)

## Evidence

- [Machine-readable measurements](summary.json)
- [SHA-256 inventory](checksums.json)
- [Run manifest](manifest.json)
- [Scenario snapshot](snapshot/scenarios.tsv)
- [Image snapshot](snapshot/images.env)
- Original Warp `.json.zst` aggregates: `warp/` (not per-request raw CSV).
- Original console logs: `logs/`; regenerated Warp analysis: `analysis/`.
- Early/insufficient DELETE runs remain in evidence, excluded from speed and percentile charts.
