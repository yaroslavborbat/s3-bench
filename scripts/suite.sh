#!/bin/sh
set -eu

scenario_file="$(dirname "$0")/../scenarios.tsv"

if [ "${1:-run}" = list ]; then
  awk '
    BEGIN { printf "%-25s %-8s %-7s %-5s %-8s %-8s %s\n", "SCENARIO", "OP", "SIZE", "JOBS", "DURATION", "OBJECTS", "BATCH" }
    NF && $1 !~ /^#/ { printf "%-25s %-8s %-7s %-5s %-8s %-8s %s\n", $1, $2, $3, $4, $5, $6, $7 }
  ' "$scenario_file"
  exit 0
fi

# Validate the full selection before starting any destructive Warp runs.
for selected in ${CASES:-}; do
  if ! awk -v name="$selected" '$1 == name { found = 1 } END { exit !found }' "$scenario_file"; then
    echo "Unknown scenario: $selected (see make scenarios)" >&2
    exit 2
  fi
done

while read -r name operation size concurrent duration objects batch <&3; do
  case "$name" in ''|\#*) continue ;; esac
  if [ -n "${CASES:-}" ]; then
    case " $CASES " in *" $name "*) ;; *) continue ;; esac
  fi
  printf '\n=== %s / %s ===\n' "${BACKEND:-rustfs}" "$name"
  "${MAKE:-make}" --no-print-directory bench \
    CASE="$name" OP="$operation" SIZE="$size" CONCURRENT="$concurrent" \
    DURATION="$duration" OBJECTS="$objects" BATCH="$batch" EXTRA= </dev/null 3<&-
done 3< "$scenario_file"
