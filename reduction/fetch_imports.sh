#!/usr/bin/env bash
# Stage 1 (fetch): import the XMM-Newton EPIC-pn PPS products from HEASARC with
# `dvc import-url`, so each .dvc file records the source URL, the S3 ETag and the
# md5 of what we downloaded. We do NOT store raw data ourselves.
#
# History (details in reduction/raw/EXPLAIN.md and docs/LOG.md):
# * 2026-11-19: imported the then-current files (SAS 18.0.0 products from 2019), without a version ID.
# * 2026-12-09: HEASARC replaced all ten with a 2024 processing (SAS 21.0.0); the records were pinned to the 2019
#   versions with ?versionId=... in each URL.
# * By 2026-12-19 HEASARC had deleted the 2019 versions. The results on them are tagged pps-2019.
# * 2026-12-20: re-imported the current (2024) files with `reduction/fetch_imports.sh --force`. Their objects carry no
#   version ID (it is "null"), so the URLs cannot be pinned. If HEASARC replaces a file again, `dvc update` reports a
#   checksum change rather than fetching other data silently.
#
# Re-running this script on a fresh clone is not needed: `dvc update -R reduction/raw` re-fetches from HEASARC and
# checks the recorded checksums. Without --force the script skips files that already have a .dvc record.
set -euo pipefail
cd "$(dirname "$0")/.."

FORCE=()
if [[ "${1:-}" == "--force" ]]; then FORCE=(--force); fi

BASE="https://nasa-heasarc.s3.amazonaws.com/xmm/data/rev0"

# ObsID  exposure-id
FILES=(
  "0511580101 PNS001"
  "0511580201 PNS001"
  "0511580201 PNU027"   # short extra exposure; fetched so the include/exclude decision is testable
  "0511580301 PNU002"
  "0511580401 PNU002"
)

for entry in "${FILES[@]}"; do
  read -r obs expo <<<"$entry"
  mkdir -p "reduction/raw/$obs"
  for kind in FBKTSR PIEVLI; do
    f="P${obs}${expo}${kind}0000.FTZ"
    out="reduction/raw/$obs/$f"
    if [[ -f "$out.dvc" && ${#FORCE[@]} -eq 0 ]]; then
      echo "skip (already imported): $out"
      continue
    fi
    echo "importing $f"
    dvc import-url "${FORCE[@]}" "$BASE/$obs/PPS/$f" "$out"
  done
done
