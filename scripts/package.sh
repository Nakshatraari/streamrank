#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
OUT="${1:-streamrank.zip}"
zip -r "$OUT" README.md LICENSE pyproject.toml requirements.txt requirements-dev.txt \
  Dockerfile Dockerfile.hf docker-compose.yml render.yaml fly.toml .dockerignore .gitignore \
  .github src static tests docs scripts artifacts/benchmarks.md artifacts/metrics.json \
  artifacts/two_tower.pt artifacts/ranker.pt artifacts/item_embeddings.npy \
  artifacts/catalog.json artifacts/interactions_train.csv \
  -x "*/__pycache__/*" "*.pyc" >/dev/null
echo "Wrote $OUT"
unzip -l "$OUT" | tail -n 5
