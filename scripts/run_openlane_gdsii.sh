#!/usr/bin/env bash
# OpenLane 2 IHP SG13G2 GDSII Tapeout Runner for comatrix_supernic_top
# Prerequisites: Docker + OpenLane 2 image (ghcr.io/efabless/openlane2:latest)
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PACK_DIR="${REPO_ROOT}/exports/ci_tapeout"

echo "[1/3] Regenerating fresh Tapeout Pack..."
python3 "${REPO_ROOT}/cli/comatrix_cli.py" tapeout-pack --out "${PACK_DIR}"

echo "[2/3] Checking OpenLane 2 config & SDC..."
ls -la "${PACK_DIR}/openlane/config.json" "${PACK_DIR}/openlane/comatrix_supernic_top.sdc"

echo "[3/3] Launching OpenLane 2 IHP SG13G2 flow via Docker..."
docker run --rm \
  -v "${PACK_DIR}:/work" \
  -w /work \
  ghcr.io/efabless/openlane2:latest \
  openlane --pdk ihp-sg13g2 /work/openlane/config.json

echo "DONE: GDSII, Magic DRC, and Netgen LVS reports written under ${PACK_DIR}/runs/"
