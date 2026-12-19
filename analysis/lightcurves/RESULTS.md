# Stage 3 — lightcurves: results

The numbers this stage measured, from `summary.json`. The method is in [`EXPLAIN.md`](EXPLAIN.md). The numbers are
kept out of that file, so that a re-derivation can read the method without seeing them
([`verification/method-files.txt`](../../verification/method-files.txt)). Moved here from `EXPLAIN.md` on 2026-12-09;
the numbers follow the outputs of the re-run on 2026-12-19.

## Count rates (whole exposures)
| Exposure | Exposure (ks) | Soft src (c/s) | Soft bkg, scaled (c/s) | Hard src (c/s) | Hard bkg, scaled (c/s) |
|---|---|---|---|---|---|
| 0101 PNS001 | 121.5 | 2.26 | 0.007 | 0.48 | 0.005 |
| 0201 PNS001 | 102.1 | 3.39 | 0.010 | 0.77 | 0.007 |
| 0301 PNU002 | 104.0 | 3.08 | 0.010 | 0.61 | 0.008 |
| 0401 PNU002 | 101.8 | 2.54 | 0.010 | 0.45 | 0.013 |

Averaged over each exposure (flares included), the background is 0.3–0.4% of the source in the soft band and 0.9–2.9% in the hard band.

## Count totals
For example 0101: 274,076 soft and 57,854 hard source counts. Every exposure's totals are in `summary.json`.
