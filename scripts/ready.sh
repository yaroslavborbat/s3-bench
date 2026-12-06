#!/bin/sh
set -eu

: "${AWS_ENDPOINT_URL:?AWS_ENDPOINT_URL must be set}"
attempt=0
until aws s3api list-buckets --cli-connect-timeout 2 --cli-read-timeout 2 >/dev/null; do
  attempt=$((attempt + 1))
  if [ "$attempt" -ge 60 ]; then
    echo "S3 endpoint did not become ready: $AWS_ENDPOINT_URL" >&2
    exit 1
  fi
  echo "Waiting for S3 ($attempt/60)..."
  sleep 2
done
echo "S3 endpoint is ready: $AWS_ENDPOINT_URL"
