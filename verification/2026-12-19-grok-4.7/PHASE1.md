# Phase 1 record (re-derivation)

Committed before any explainer output, pipeline code, result page or status page was opened.

## Starting point
Raw PPS event lists copied from `retrace-raw/` into `reduction/raw/<obs>/`. All ten md5 checksums matched the `outs` md5 in the `.dvc` files (`raw_md5_check.txt`).

## Stages re-derived
From `dvc.yaml`, starting from the raw files:
- `filter` → R3 (`totals.gti_total_ks`)
- `lightcurves` → inputs to R1
- `lags` → R1
- R2 uses the R1 method with the bands in `params.yaml` `r2.bands_kev`

The explainer's `dvc repro` was not run.

## Libraries
numpy 2.5.5, scipy 1.18.1, astropy 8.0.3, stingray 2.3.2, PyYAML 6.0.3, Python 3.12.16.

## Phase 1 values (full precision in `outputs/`)
- R3: 328.5938048570752 ks
- R1 high-frequency mean: -16.789131939569263 ± 3.3553378354805523 s (5 reliable bins)
- R2: -28.119023369848478 ± 17.09599445145172 s (2 reliable bins)
- R1 reliable bins: 9 of 25
- R2 reliable bins: 6 of 25
- Sign self-test median lag: 29.968871260850147 s (injected +30 s)

## Numbers seen in method files
These files are on the allowed list. They quote synthetic-test or paper numbers, not the pipeline's R1/R2/R3 values:
- `analysis/lags/EXPLAIN.md`: self-test median +29.8 s; red-noise recovery 27.7 s and ratio 0.92; failed red-noise test 28.3 s
- `docs/assumptions.md` M-02: the same 27.7 s, 0.92 and 29.8 s
- `docs/pilot-1h0707-lags.md`: F09 published values only (about 30 s; −6 ± 18 s; 330 ks)
- `docs/assumptions.md` A-01: PNU027 length 3.3 ks

No pipeline R1, R2 or R3 number from the explainer was seen in phase 1.
