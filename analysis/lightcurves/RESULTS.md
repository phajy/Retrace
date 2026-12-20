# Stage 3 — lightcurves: results

The numbers this stage measured, from `summary.json`. The method is in [`EXPLAIN.md`](EXPLAIN.md). The numbers are
kept out of that file, so that a re-derivation can read the method without seeing them
([`verification/method-files.txt`](../../verification/method-files.txt)). Moved here from `EXPLAIN.md` on 2026-12-09,
unchanged.

**Processing:** the numbers below are from the archive's 2024 processing (SAS 21.0.0), re-run on 2026-12-20, except where a section says it is on the 2019 processing (SAS 18.0.0; the tag `pps-2019` holds those outputs). How far the change moved each number is in
[`results/checks/processing-2024/`](../../results/checks/processing-2024/RESULT.md).

## Count rates (whole exposures)
| Exposure | Exposure (ks) | Soft src (c/s) | Soft bkg, scaled (c/s) | Hard src (c/s) | Hard bkg, scaled (c/s) |
|---|---|---|---|---|---|
| 0101 PNS001 | 121.5 | 2.54 | 0.022 | 0.54 | 0.014 |
| 0201 PNS001 | 102.1 | 3.83 | 0.032 | 0.87 | 0.022 |
| 0301 PNU002 | 104.0 | 3.48 | 0.030 | 0.70 | 0.025 |
| 0401 PNU002 | 101.8 | 2.87 | 0.032 | 0.53 | 0.039 |

Averaged over each exposure (flares included), the background is ~1% of the source in the soft band and 2.5–7.5% in the hard band.

## Count totals
For example 0101: 309,158 soft and 65,652 hard source counts. Every exposure's totals are in `summary.json`.
