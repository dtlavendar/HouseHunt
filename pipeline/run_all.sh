#!/usr/bin/env bash
# Runs the full pipeline locally in sequence. For dev / smoke tests.
set -euo pipefail

cd "$(dirname "$0")/.."

echo "==> HUD FMR ingestion"
python -m pipeline.ingest.hud_fmr || echo "(hud_fmr exited with non-zero — continuing)"

echo "==> Listings ingestion"
python -m pipeline.ingest.listings_api || echo "(listings_api exited with non-zero — continuing)"

echo "==> Price scoring"
python -m pipeline.scoring.price_score

echo "==> Expired cleanup"
python -m pipeline.cleanup_expired

echo "==> Pipeline complete"
