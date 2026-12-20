# Stage 2 — filter (event selection, regions, flare GTIs) — reduction v0

Script: `filter.py` · parameters: `params.yaml` → `exposures`, `filter` · numbers: `summary.json`, described in
[`RESULTS.md`](RESULTS.md)
· outputs: `output/` (DVC-tracked): one `<ObsID>_<expo>_filtered.fits` per exposure and
`diag_*.png` · column hashes: `content_hashes.json` (in git).

## What was done and why
1. **Source position.** Iterative centroid of PATTERN ≤ 4, FLAG == 0 events with PI 300–10 000 eV (both
   ends included), starting at the header RA_OBJ/DEC_OBJ (A-03). Each step takes the mean sky X and Y of the
   events within 20″ of the current position, until it moves less than 0.001 sky pixel. The centroid's offset from
   RA_OBJ is reported as a diagnostic only: the small-angle distance √((Δα cos δ)² + Δδ²) between the centroid's
   RA/Dec and RA_OBJ/DEC_OBJ. The source must lie on CCD 4. Whether the 35″ (8.5 pixel) circle lies inside the Large
   Window active rows (RAWY 103–199) is not tested on its own. The effective-area step (item 4) rounds each grid point
   to its nearest RAW pixel, so any part of the circle beyond the last active row's outer edge (RAWY 199.5) would
   lower the source circle's good-pixel fraction.
2. **Source region.** 35″ circle (paper). Like the background circle, it leaves out its edge: an event is inside
   when its distance from the centre is less than 35″.
3. **Background region** (A-04). 35″ circle on CCD 4 at the same RAWY as the source (same distance
   from the readout node, K13), centred 25 RAWX pixels away (103″). Sky↔RAW positions use an affine
   least-squares fit of RAWX and RAWY to sky X and Y. The fit uses the FLAG == 0 events on CCD 4, thinned to
   every k-th event in list order, with k = max(1, ⌊N/300 000⌋) for N such events. The fit residual should be at the
   level of pixel quantisation (1/√12 of a pixel).
4. **Effective areas.** A 0.5″ grid in each circle is mapped to RAW pixels and looked up in a mask of
   pixels that recorded FLAG == 0 events. `BACKRAT` (background → source scaling) is the source circle's effective
   area divided by the background circle's.
5. **Flare screen** (A-05). Full-field (every CCD in the event list) PATTERN == 0, FLAG == 0 events with PI 10 000–12 000 eV (both
   ends included) are counted in 100 s bins. The bins start at the first CCD-4 standard GTI start, and the last
   bin reaches to or past the last stop. A bin's rate is its counts divided by the part of the bin inside the
   CCD-4 standard GTIs; bins with none are dropped. Bins with a rate below 0.4 c/s (strictly) are kept.
   These flare GTIs are stored with the CCD standard GTIs, their intersection, and the PPS's own optimised GTIs
   (the `SRC_GTIS` table of each exposure's FBKTSR file, kept for comparison only).
   The total length of the intersection over the four included exposures is R3, the net exposure
   (`totals.gti_total_ks`). **Events are not cut by the flare GTIs here.** The
   choice is made downstream (see `analysis/lags/EXPLAIN.md`).
6. **Kept events:** FLAG == 0, PATTERN ≤ 12, PI 200–12000 eV, inside the CCD-4 standard GTIs (START ≤ TIME < STOP). The timing
   pattern cut (PATTERN ≤ 4) is applied in the light-curve stage so it can be varied (A-07).

The energy limits in items 1 and 5, the fit sample in item 3, the flare bins and the flare-rate denominator in item 5
were stated precisely on 2026-11-21, after a verifier's report
([report](../../verification/2026-11-21-gpt56sol-solo/REPORT.md)). Each was read from `filter.py`; the method is unchanged.
Two more details were stated on 2026-12-19, after the verifier of the planted-mistake test found them
([report](../../verification/2026-12-19-grok-4.7/REPORT.md)): where the PPS's optimised GTIs come from (item 5), and
that the source circle's fit inside the active rows is checked only through its good-pixel fraction (item 1). The code
and the method are unchanged.

## Results
In [`RESULTS.md`](RESULTS.md). They are kept out of this file, so that a re-derivation can read the method without
seeing them ([`verification/method-files.txt`](../../verification/method-files.txt)).

## Checks run
* The source should be single-CCD: the fraction of source-circle events on CCD 4 is recorded for every exposure.
* The Sky↔RAW map residuals are compared with the quantisation level.
* Diagnostic plots inspected by eye (`output/diag_*.png`): whether either region contains a visible point source,
  whether the background circle avoids the out-of-time streak and the chip gap, and how the source-region light curve
  compares with the scaled background. What they show is in [`RESULTS.md`](RESULTS.md).
* Content hashes (sha256 of each data column, canonical big-endian; `tools/fits_hashes.py`) of every
  binary table in the written files go to `content_hashes.json`, which is git-tracked so a verifier on a
  fresh clone has a reference to compare FITS products by content, not file bytes. (Until 2026-11-19 this
  file sat inside the DVC-tracked `output/` folder, where a fresh clone could not see it; see `docs/LOG.md`.)

## Known limitations
* Not reprocessed with SAS; no check of the PPS calibration against SAS 8 (M-01).
* The good-pixel mask is "pixels with any FLAG == 0 event". It is coarse, and matters only where a circle reaches
  the chip edge or bad pixels.
* Some source PSF-wing light reaches the background circle (103″ away, on a PSF spoke path).
  This is harmless for lags (see A-04) but would matter for spectra.
* EPIC-pn counting-mode intervals during strong flares are not separately identified (they fall in
  flaring periods; the standard GTIs exclude most of them).
