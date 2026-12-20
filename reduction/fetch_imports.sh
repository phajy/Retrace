#!/usr/bin/env bash
# Stage 1 (fetch): import the XMM-Newton EPIC-pn PPS products from HEASARC with
# `dvc import-url`, so each .dvc file records the source URL, the S3 ETag and the
# md5 of what we downloaded. We do NOT store raw data ourselves.
#
# Each URL names the S3 object version (?versionId=...), so it always means the same bytes. On 2026-11-19 this
# script imported the then-current files without a version ID. HEASARC replaced all ten on 2026-12-09 with a newer
# processing; the earlier versions stay in the bucket's version history, and the records were pinned to the
# versions imported (same checksums and sizes; docs/LOG.md, 2026-12-09). The IDs below are those versions.
# By 2026-12-19 HEASARC had deleted them (NoSuchVersion), so this script now fails; it is to be replaced when the
# pipeline is re-run on the current processing (reduction/raw/EXPLAIN.md).
#
# Re-running this script on a fresh clone is not needed: `dvc pull` (from a remote)
# or `dvc update reduction/raw/*/*.dvc` re-fetches from HEASARC and checks hashes.
set -euo pipefail
cd "$(dirname "$0")/.."

BASE="https://nasa-heasarc.s3.amazonaws.com/xmm/data/rev0"

# ObsID  exposure-id  version of the pn flare-background time series (FBKTSR)  version of the calibrated pn event
# list (PIEVLI)
FILES=(
  "0511580101 PNS001 7RKVH1lhO2IBwm7dvITTzX_MmLVLusnc fWjPF4nuTUd3d5S79aJEpF3bw4XA9qQA"
  "0511580201 PNS001 5YRqP.Q6IyE6IGruN0C6b6VIvpIqIpAn G1ecJA6HI7RSex.4WlxyOScjqDX2_NiF"
  "0511580201 PNU027 CcUQhbb2ZpycgJgZnNjbDrN5_i.LMGkt jFIJTvOOEZJL3bb9jbQk9wQD9VYXNzgc"   # short extra exposure; fetched so the include/exclude decision is testable
  "0511580301 PNU002 LXc6sF._7T58cTr7hayc2ScobarDXhlv wFi_0Vbta5R1eKh6XS16Kjspq4NGkA9H"
  "0511580401 PNU002 X0a5f2uVqv_z5252V9s2IJpykRdzKxth wCQr74dAvWB68NdESYTSGXL_ULfQMbQ9"
)

for entry in "${FILES[@]}"; do
  read -r obs expo v_fbktsr v_pievli <<<"$entry"
  mkdir -p "reduction/raw/$obs"
  for kind in FBKTSR PIEVLI; do
    f="P${obs}${expo}${kind}0000.FTZ"
    if [[ $kind == FBKTSR ]]; then version=$v_fbktsr; else version=$v_pievli; fi
    out="reduction/raw/$obs/$f"
    if [[ -f "$out.dvc" ]]; then
      echo "skip (already imported): $out"
      continue
    fi
    echo "importing $f"
    dvc import-url "$BASE/$obs/PPS/$f?versionId=$version" "$out"
  done
done
