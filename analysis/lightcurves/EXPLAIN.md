# Stage 3 — lightcurves

Script: `lightcurves.py` · parameters: `exposures`, `lightcurves` · numbers: `summary.json`, described in
[`RESULTS.md`](RESULTS.md)
· outputs: `output/<exposure>_lc.fits` and `output/lc_<exposure>.png` (DVC-tracked)
· column hashes: `content_hashes.json` (in git).

## What was done and why
For each included exposure, the source- and background-region events from the filter stage are binned
on a regular **10 s** grid (A-06) from the start of the CCD standard GTIs. The grid holds ⌊(last stop − first
start)/10 s⌋ whole bins, so a final partial bin is dropped (stated on 2026-11-21 after a verifier's
[report](../../verification/2026-11-21-gpt56sol-solo/REPORT.md); read from `lightcurves.py`, method unchanged). Bands are **0.3–1 keV (soft)**
and **1–4 keV (hard)** (F09 Fig. 3), with PI in [lo, hi) eV. **PATTERN ≤ 4** (A-07; F09's stated selection;
Z10 says patterns were relaxed for timing, so PATTERN ≤ 12 is the first sensitivity test).

Each bin stores raw source and background counts per band, the fraction of the bin inside the standard
GTIs (`FRACEXP`) and the fraction inside the flare-screen GTIs (`IN_FLAREGTI`). The background scaling
`BACKRAT` (from the filter stage) is in the header. **No background subtraction, gap filling or segment selection
happens here.** Those are lag-stage choices, kept separate so they can be varied without rebinning.

## Results
In [`RESULTS.md`](RESULTS.md). They are kept out of this file, so that a re-derivation can read the method without
seeing them ([`verification/method-files.txt`](../../verification/method-files.txt)).

## Checks run
* Count totals per band are recorded in `summary.json`.
* Content hashes of every column of each light-curve FITS file (`tools/fits_hashes.py`) are written to
  the git-tracked `content_hashes.json`, as a reference for verifiers.
* The plots `output/lc_*.png` were generated (200 s bins, source vs scaled background per band) for visual inspection.
