# Stage 2 — filter: results

The numbers this stage measured, from `summary.json`. The method is in [`EXPLAIN.md`](EXPLAIN.md). The numbers are
kept out of that file, so that a re-derivation can read the method without seeing them
([`verification/method-files.txt`](../../verification/method-files.txt)). Moved here from `EXPLAIN.md` on 2026-12-09,
unchanged.

**Processing:** the numbers below are from the archive's 2024 processing (SAS 21.0.0), re-run on 2026-12-20, except where a section says it is on the 2019 processing (SAS 18.0.0; the tag `pps-2019` holds those outputs). How far the change moved each number is in
[`results/checks/processing-2024/`](../../results/checks/processing-2024/RESULT.md).

## Source position and regions
* The centroid is 0.4–1.4″ from RA_OBJ (0.7–1.9″ on the 2019 processing) in all exposures. All source-region events are on CCD 4, at RAWX ≈ 37,
  RAWY ≈ 190–191. The Large Window active rows are RAWY 103–199. Measured from pixel centres, the 35″ (8.5 pixel)
  circle's top edge is at RAWY 198.3–199.4: past the last active row's centre in 0101 PNS001, 0201 PNS001 and 0201
  PNU027, but inside its outer edge (199.5). So the circle just fits inside the chip, as the good-pixel fraction below
  confirms (stated on 2026-12-19, after the planted-mistake test's verifier raised it).
* The source is single-CCD: 100% of the source-circle events are on CCD 4 in every exposure.
* Sky↔RAW fit residual ≈ 0.29–0.32 pixel, consistent with pixel quantisation (1/√12 = 0.29).
* Both circles are fully on good pixels: 3848.45 arcsec² each, so `BACKRAT` = 1.000.

## Exposures and flare screen
| Exposure | Std GTI (ks) | After flare screen (ks) | Longest clean stretch (ks) | Src counts* | Bkg counts* |
|---|---|---|---|---|---|
| 0101 PNS001 | 121.5 | 110.3 | 35.1 | 347,736 | 3,705 |
| 0201 PNS001 | 102.1 | 76.3 | 10.3 | 364,019 | 3,489 |
| 0201 PNU027 (excluded, A-01) | 3.3 | 1.2 | 0.7 | 4,271 | 44 |
| 0301 PNU002 | 104.0 | 68.9 | 7.6 | 286,119 | 2,763 |
| 0401 PNU002 | 101.8 | 73.3 | 24.5 | 247,412 | 2,441 |

\* 0.3–10 keV, PATTERN ≤ 4, inside the flare-screened GTIs.

Totals for the four included exposures: 429.4 ks standard GTI; **328.8 ks after the flare screen**
(304.1 ks after scaling by LIVETIME/ONTIME; 328.6 ks and 303.9 ks on the 2019 processing). F09 quotes 330 ks net pn exposure. **Comparison only:** the
0.4 c/s threshold was set from the SAS-thread recipe before this number was seen, and we don't know
which definition of "net exposure" F09 used. So the near-agreement is not evidence that our screen
matches theirs. The PPS optimised screen (SAS 21; thresholds 3.9–4.6 c/s on a 0.5–7.5 keV
source-excluded rate) removes nothing, as it did on the 2019 processing.

**Consequence for timing:** after the 0.4 c/s screen no orbit keeps a clean stretch longer than 35 ks
(as short as 7.6 ks in 0301). This can't give the ~1e-5 Hz frequencies in F09 Fig. 3, or the
"4 segments of about 100 ks" in Z10. That is why the timing baseline uses whole-orbit segments with
background subtraction (A-09).

## Diagnostic plots
Neither region contains a visible point source. The background circle lies off the out-of-time streak and clear of the
chip gap. The source-region light curve is 1–2 orders of magnitude above the scaled background, except in the
strongest flares (end of orbit 0301, up to ~1 c/s in 0.3–10 keV).

## Differences found by verifiers
The four details stated in `EXPLAIN.md` on 2026-11-21: the verifier's own choices for them changed a few events per
region, and neither the selected windows nor R3
([report](../../verification/2026-11-21-gpt56sol-solo/REPORT.md)).
