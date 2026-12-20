# Change of processing, 2019 → 2024 (assumption M-01): result

Check: a **sensitivity test** of assumption M-01, run by the explainer (Claude Opus 5.5 in Claude Code) on 2026-12-20.
**Not independent:** the explainer computed the results and wrote the comparison script.

**Why it was run.** HEASARC replaced the archive files our results were computed from, PPS products made with
SAS 18.0.0 in 2019, with a reprocessing of the same raw data made with SAS 21.0.0 in 2024, and then deleted the 2019
versions ([details](../../../reduction/raw/EXPLAIN.md)). The pipeline was re-run on the 2024 files with no change to its
code, parameters, plans or comparison rules. This page says how far that moved each result. The results on the 2019
processing, and every check of them, are tagged `pps-2019`.

## What was run
```bash
reduction/fetch_imports.sh --force   # re-import the ten files from HEASARC (2026-12-20)
dvc repro                            # every stage, with unchanged code and parameters
python tools/compare_processing.py --base pps-2019 --out results/checks/processing-2024/comparison.json
```
[`tools/compare_processing.py`](../../../tools/compare_processing.py) compares the git-tracked outputs at the tag
`pps-2019` (commit `525bcdb`) with the new ones. It applies no rule of its own: the outcomes below are the
ones the frozen comparison stages wrote on each processing. Its output is [`comparison.json`](comparison.json).

## Outcome: R1 and R2 moved by less than 0.1 of their errors, R3 by 0.2 ks, and no comparison outcome changed
Errors are ±1σ. "Change" is the 2024 value minus the 2019 value, also in units of the 2019 error.

| Result | 2019 processing | 2024 processing | Change |
|---|---|---|---|
| R1: weighted mean lag of the reliable bins in 0.7–5 mHz | −16.79 ± 3.36 s (5 bins) | −16.90 ± 3.35 s (5 bins) | −0.11 s (−0.03σ) |
| R1: weighted mean lag of the reliable bins in 0.1–0.5 mHz | +81.48 ± 15.29 s (3 bins) | +81.58 ± 15.29 s (3 bins) | +0.10 s (+0.01σ) |
| R1: frequency where the lag changes sign | 5.947×10⁻⁴ Hz | 5.943×10⁻⁴ Hz | −3.9×10⁻⁷ Hz |
| R1: reliable bins | 9 of 25 | the same 9 of 25 | largest change of a reliable bin: −0.27 s (−0.033σ), at 3.05–4.27 mHz |
| R1 against F09 Fig. 3 | agrees, with differences; bins 3 and 9 beyond our own spread; rms z_F 0.98 | agrees, with differences; bins 3 and 9 beyond our own spread; rms z_F 0.97 | outcome unchanged |
| **R2**: weighted mean lag, 0.5–1 vs 3–7 keV, reliable bins in 0.7–5 mHz | −28.12 ± 17.10 s (2 bins) | −26.65 ± 17.28 s (2 bins) | +1.47 s (+0.09σ) |
| R2: reliable bins | 6 of 25 | the same 6 of 25 | largest change of a reliable bin: +2.11 s (+0.090σ), at 0.79–1.11 mHz |
| R2 against F09's −6 ± 18 s (registered rule) | z_F = −1.23, agrees, with differences; own spread 7.25 s; within it: no | z_F = −1.15, agrees, with differences; own spread 7.36 s; within it: no | outcome unchanged |
| **R3**: net exposure after the flare screen | 328.59 ks | 328.79 ks | +0.20 ks |
| Standard GTIs, four included exposures | 429.40 ks | 429.40 ks | none |

## What changed underneath
* **The flare screen.** Its 100 s bins near the 0.4 counts/s threshold fell differently in two exposures:
  0301 PNU002 +0.3 ks; 0401 PNU002 −0.1 ks. That is the whole change in R3. The R1 and R2 timing windows
  are not cut by the flare screen (A-09) and did not move; they contain the same gap bins.
* **Events.** Source counts (0.3–10 keV, PATTERN ≤ 4, inside the flare-screened GTIs) changed by
  0101 PNS001 −1 (−0.00%), 0201 PNS001 +345 (+0.09%), 0301 PNU002 +1,028 (+0.36%), 0401 PNU002 −213 (−0.09%), partly through the
  changed GTIs. Which part of the
  reprocessing moved individual events (calibration of energies, flags or patterns) was not investigated.
* **The source centroid** moved by up to 0.44″ relative to RA_OBJ, but its position in RAW pixels moved by
  less than 0.001 pixel, so the regions cover the same pixels.
* **The PPS's own flare threshold** (`FLCUTTHR`, not used by our screen) changed in
  0101 PNS001 (4.011 → 4.003), 0201 PNU027 (0.271 → 0.325).

## What this shows, and what it does not
* **Facts:** on these data, the change from the 2019 to the 2024 PPS processing moves R1 and R2 by less than 0.1 of
  their errors, and R3 by 0.20 ks. Neither comparison with F09 changes its outcome.
* **Not tested:** the difference that M-01 is mainly about, PPS products against a reduction with SAS 8.0.0 as F09
  used (reduction v1). Nor does this test any of our own filtering choices (A-02 to A-05).
* **Checks:** the independent checks made on the 2019 processing are stale on the 2024 processing. An independent
  re-run and re-derivation on the 2024 processing (2026-12-20, [report](../../../verification/2026-12-20-grok-4.7/REPORT.md)) matched for
  R1, R2 and R3. The match
  tolerances verifiers have used (0.10σ for R1 and R2, 100 s for R3) would tell the two processings apart for R3, but
  not for R1 or R2.

## Provenance
The numbers on this page were written by script from [`comparison.json`](comparison.json), which
`tools/compare_processing.py` made on 2026-12-20 from the outputs at `pps-2019` and the outputs of the 2024 re-run in
the commit that adds this page.
