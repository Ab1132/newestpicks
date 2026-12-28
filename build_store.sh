#!/usr/bin/env bash
set -euo pipefail
export SITE_BASE_URL=https://www.newestpicks.com
out=${1:-_site}
python3 build_catalog.py "$out"
python3 build_markets.py "$out"
python3 build_videos.py "$out"
python3 discovery.py "$out"
python3 verify_public_build.py "$out"
