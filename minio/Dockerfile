FROM golang:1.27.0 AS build

ENV CGO_ENABLED=0 GOBIN=/out

# The upstream release images are no longer publicly pullable.
RUN --mount=type=cache,target=/go/pkg/mod \
    --mount=type=cache,target=/root/.cache/go-build \
    go install -p=4 -trimpath \
      -ldflags="-s -w -X github.com/minio/minio/cmd.Version=2025-10-15T17:29:55Z -X github.com/minio/minio/cmd.ReleaseTag=RELEASE.2025-10-15T17-29-55Z" \
      github.com/minio/minio@v0.0.0-20251015172955-9e49d5e7a648

RUN mkdir -p /out/data

FROM gcr.io/distroless/static-debian13:nonroot

COPY --from=build /out/minio /usr/local/bin/minio
COPY --from=build --chown=65532:65532 /out/data /data

EXPOSE 9000 9001
VOLUME ["/data"]
ENTRYPOINT ["/usr/local/bin/minio"]
CMD ["server", "/data", "--console-address", ":9001"]
