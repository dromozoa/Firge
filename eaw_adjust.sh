#!/bin/bash
# Apply EAW-based width adjustment to built fonts.
# Usage: ./eaw_adjust.sh [input_dir] [output_dir]
# Produces, for each <name>.ttf in input_dir:
#   <output_dir>/<name>-half.ttf  (Ambiguous treated as half width)
#   <output_dir>/<name>-full.ttf  (Ambiguous treated as full width)
set -e

BASE_DIR=$(cd $(dirname $0); pwd)
INPUT_DIR=${1:-${BASE_DIR}/build}
OUTPUT_DIR=${2:-${BASE_DIR}/build/eaw}

mkdir -p "${OUTPUT_DIR}"

for P in "${INPUT_DIR}"/*.ttf; do
    [ -f "$P" ] || continue
    NAME=$(basename "$P" .ttf)
    for MODE in half full; do
        OUT="${OUTPUT_DIR}/${NAME}-${MODE}.ttf"
        echo "=== ${NAME} (${MODE}) ==="
        "${PYTHON:-python3}" "${BASE_DIR}/eaw_adjust.py" "$P" "$OUT" --ambiguous "$MODE"
    done
done
