# S3 benchmark lab

A reproducible, single-host S3 comparison using Docker Compose and MinIO Warp.
Run the same predefined workload against RustFS, SeaweedFS, VersityGW, and MinIO;
keep private working runs in `_out/`; publish self-contained Markdown reports,
SVG charts, version snapshots, and original Warp aggregates in `results/`.

## Read published results

**[Browse published runs](results/README.md)** — no cloning or local execution required.

Every publication includes the scenario definitions, image references, observed
container image identities and OCI version/revision labels where available, environment limitations, operation summaries,
latency charts, throughput timelines, original evidence, and SHA-256 checksums.
Missing measurements and insufficient samples appear as N/A, not zero.

## Requirements

- Docker Engine and Docker Compose 2.20+ with `include` support.
- GNU Make, Bash, and Python 3 (standard library only) on the host.
- Internet access for the first image pull/build.

Warp and reporting dependencies run in containers. No host Go, Matplotlib,
Zstandard, registry, PostgreSQL, or Hive installation is required.

## Run the predefined comparison

```sh
make up-all
make bench-all
make report
```

`up-all` starts four independent local servers and waits for authenticated S3
connectivity. `bench-all` runs all 14 scenarios sequentially on each backend.
It creates one shared run directory and prints progress/results as they arrive.
`report` processes saved evidence without contacting the S3 servers.

One backend, or a subset of scenarios:

```sh
make up BACKEND=rustfs
make suite BACKEND=rustfs
make suite BACKEND=seaweedfs CASES='put-tiny put-small put-package'
make bench-all CASES='put-small put-small-parallel head-small'
make scenarios
```

Benchmarks do not start servers automatically. There are up to seven minutes of
measured phases per backend, or 28 minutes for all four; setup and cleanup take
additional time. DELETE prepares 5,000 objects for single deletion and 10,000
for batched deletion. Preparation can take several minutes on a slow PUT backend;
it uses the same concurrency as the DELETE measurement. DELETE can end early
after exhausting its prepared objects.

**Warp completely clears the selected bucket before and after each benchmark.**
The default `s3-bench-warp` bucket is disposable. Never select a bucket containing
artifacts you want to keep. Avoid running two jobs against the same bucket.

## Working runs and published reports

```text
_out/                              # ignored by Git
  latest                           # last created run ID
  <run-id>/
    manifest.json                  # origin, expected cases, versions, environment
    snapshot/                      # scenarios, images, Compose files, build recipe
    records/                       # per-case parameters, status, timestamps
    warp/                          # original compressed Warp aggregates
    logs/                          # live console output
    analysis/                      # regenerated output from pinned Warp analyzer
    summary.json                   # normalized metrics and completeness
    charts/                        # SVG charts + PNG overview
    README.md                      # generated report
    checksums.json
results/                           # curated publications, tracked by Git
  README.md                        # publication index
  <publication-id>/                # complete copy of a reported run
```

New benchmarks write to `_out/` by default. Per-case records preserve failures
and interruptions. Reusing an already recorded backend/scenario pair is rejected;
start a new run instead. `RUN=<id>` can explicitly select a run where appropriate.

## Generate and publish

```sh
make report                              # latest run
make report RUN=<run-id>
make publish RUN=<run-id> NAME=my-nvme-comparison
```

`make publish` regenerates the report, checks completeness and checksums, and
copies it into a new `results/NAME` directory. It updates the publication index.
It **does not commit, push, upload, or overwrite an existing publication**.
Review the generated files, then use your normal Git workflow to share them.

Missing/failed executions prevent publication by default. After reviewing the
limitations, `ALLOW_PARTIAL=1` explicitly permits a clearly labelled partial
report. An executed case with too few samples is retained as insufficient data,
not classified as a missing execution or converted to a zero-speed result.

## Charts and interpretation

Reports include:

- Objects/s and, for data transfers, MiB/s comparisons for each scenario.
- p50/p90/p99 latency from the pinned Warp analyzer, at Warp's printed precision.
- One-second throughput timelines aligned relative to each test's own start.
- A compact overview and a machine-readable metric table.

The reporter reads Warp JSON aggregates directly for rates and time segments.
It runs the pinned Warp analyzer for latency summaries rather than averaging
window percentiles. Preparation PUTs are excluded from GET/HEAD/LIST results.
LIST returns many objects per request; batched DELETE removes many objects per
request, so reports show request and object rates separately.

The default Warp mode stores aggregated `.json.zst`, **not individual-request
raw CSV**. Original aggregates are retained byte-for-byte; reports cannot recover
missing per-request measurements. COPY is not covered by this suite. The
MinIO-specific `fanout` API is not a substitute for S3 `CopyObject`.

Treat p99 from very small request counts cautiously. The DELETE pools allow up to
5,000 single-object requests and 100 batches of 100 objects. This provides more
samples before the pool runs out, but exceptionally fast backends can still
exhaust it before 30 seconds; increasing duration alone does not replenish it.
Insufficient samples remain N/A rather than a speed measurement.

To rerun only DELETE on all backends and generate a report:

```sh
make bench-all CASES='delete-single delete-batch'
make report
```

This creates a new run containing only the selected scenarios. Repeat trials,
equal durability/fsync guarantees, cache state, disk layout, and background
activity should be established before drawing production conclusions.
The report records unknowns explicitly instead of assuming equivalence.

## Backends

| BACKEND | Configured implementation | Host S3 endpoint | Host console |
| --- | --- | --- | --- |
| `rustfs` | RustFS 1.0.7 | `http://localhost:19000` | `http://localhost:19001` |
| `seaweedfs` | SeaweedFS 4.56, `mini` | `http://localhost:18333` | Not published |
| `versitygw` | VersityGW v1.11.0, POSIX | `http://localhost:17070` | Not enabled |
| `minio` | MinIO RELEASE.2025-10-15T17-29-55Z | `http://localhost:19100` | `http://localhost:19101` |

Each server has its own volume. Ports do not overlap Hive's local profiles.
Container-internal endpoints are used for benchmarks. All servers use synthetic
local credentials `bench-access` / `bench-secret-key`; copy `.env.example` to
`.env` to override credentials or host ports. Credentials and container
environments are not included in captured metadata or configuration snapshots.

Pulled server/Warp images are pinned by digest in `images.env`. The upstream
MinIO images are no longer publicly pullable: this project builds the official
Go module at commit `9e49d5e7a648` with Go 1.27.0. The Dockerfile and build flags
are included in run snapshots. First-time builds download dependencies; later
builds use Docker caches. `make build BACKEND=minio` only builds the image.

## Scenario definitions and manual runs

`scenarios.tsv` is the executable source of truth. It defines operation, size,
concurrency, duration, preparation pool, and delete batch size. `make scenarios`
lists the table. The suite includes PUT sizes from 256 B to 16 MiB, parallel
small/package PUTs, three GET sizes, HEAD, LIST, single/batch DELETE, and mixed I/O.
All measured phases are configured for 30 seconds; Warp may trim boundary
segments from its report. The largest GET preparation pool is 512 MiB.

Scenario parameters override manual `OP`, `SIZE`, `CONCURRENT`, `DURATION`,
`OBJECTS`, `BATCH`, and `EXTRA` settings. Use a manual run for ad hoc investigation:

```sh
make bench BACKEND=rustfs OP=put SIZE=1KiB CONCURRENT=1 DURATION=30s
```

Defaults: `BACKEND=rustfs`, `OP=put`, `SIZE=1KiB`, `CONCURRENT=1`, `DURATION=30s`,
`OBJECTS=1000`, `BATCH=1`, `BUCKET=s3-bench-warp`. `EXTRA` passes additional Warp
flags; avoid changing the output format if you need JSON report generation.

## Analyze original evidence

`make analyze` requires `FILE`. Use `make report` for a full run report.

```sh
make analyze FILE=_out/<run-id>/warp/<file>.json.zst
make analyze FILE=results/<publication-id>/warp/<file>.json.zst
make warp ARGS='cmp /out/<run-a>/warp/<file>.json.zst /out/<run-b>/warp/<file>.json.zst'
make warp ARGS='--version'
```

Compare the same operation, object size, and concurrency. The pinned Warp 1.3.1
has CLI analysis; it does not include the newer `analyze --web` interface.
See [Warp](https://github.com/minio/warp) for underlying benchmark semantics.

## External endpoints

External benchmarks need no local server. Configure credentials in `.env` or
exported environment variables, then run:

```sh
make bench BACKEND=remote ENDPOINT=s3.example.test:9000 OP=put
make suite BACKEND=remote ENDPOINT=s3.example.test:9000
make ready ENDPOINT=s3.example.test:9000
```

`ENDPOINT` is `host:port` without a scheme and must be reachable from the Warp
container. `localhost` names that container; a host service bound to a reachable
interface can use `host.docker.internal:PORT`. Set `S3_TLS=true` for Warp TLS,
`SCHEME=https` for readiness, and `S3_REGION` as required. The readiness check
requires permission to list buckets. Do not override ENDPOINT for `bench-all`:
each backend should select its own endpoint.

## Maintenance

```sh
make help
make config
make report-test
make ps
make logs BACKEND=seaweedfs
make down                                # retains volumes and all evidence
make destroy                             # removes server volumes, retains evidence
```

Backend discovery uses the `io.s3-bench.backend=true` label in the resolved
Compose configuration. Metadata capture never starts a tool container or runs
backend binaries: it records the configured reference, the running container's
actual Image ID, RepoDigests and an allowlist of OCI version/revision/source/date
labels. Missing labels remain unknown. Locally built images can have no
RepoDigests; their Image ID and build recipe hash are retained. The Dockerfile
snapshot preserves source revision and build parameters without parsing a
backend-specific version command. `.env` overrides are resolved by Compose;
container environments and build arguments are not serialized.

The report container pins Warp, Matplotlib, and Zstandard versions in its build
recipe. Unit tests cover aggregate interpretation, missing samples, percentile
parsing, run grouping, failure records, and safe publication.
