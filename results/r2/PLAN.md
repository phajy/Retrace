# R2: registered before it is computed — how R2 is computed and compared with Fabian et al. 2009

**Status (2026-12-09): the version for registration.** Written by the explainer (Claude Opus 5.5 in Claude Code); the
maintainer approved the draft for step 2 on 2026-12-09. The plan is registered by the commit that adds it together with
the code and its tests, tagged `r2-registered` (step 3 below): that commit's version is the registered one. No R2 value
existed when it was written: nothing in the repository had computed light curves or lags in the R2 bands (searched on
2026-12-09; the only mentions of the bands were R2's definition and labels in the issue forms), and the code was run
only on R1's bands and on made-up data ([`analysis/r2/EXPLAIN.md`](../../analysis/r2/EXPLAIN.md), "Checks"). After
registration, any change is an amendment: it is made in a new commit with its reason, and the outcome under the
registered rule stays the primary outcome ([`docs/METHODOLOGY.md`](../../docs/METHODOLOGY.md#comparing-with-a-publication)).

F09 = Fabian et al. 2009, *Nature* 459, 540 (arXiv:0905.4383).

## Why R2 is done this way
R1's comparison plan was fixed before F09's figure was digitised, but after R1 itself had been computed. For R2 the
assumptions, the comparison rule, the code and its tests are all fixed before our R2 value exists, and the order is
made checkable by timestamps the explainer cannot set (step 3). R2 also tests three things the pilot has not met yet: a
published value that is consistent with zero, a band so faint that few frequency bins may be reliable, and adding a
result without making the checks of R1 and R3 stale.

## What F09 says
One sentence in F09's Supplementary Information (read from the arXiv source of 0905.4383v1): the mean lag above
7×10⁻⁴ Hz between the 0.5–1 keV and 3–7 keV bands is −6 ± 18 s, which F09 reads as the iron-L and iron-K features
varying together. F09 says nothing else about it: not the upper frequency limit, the frequency bins, how the mean is
weighted, the segments, how the error is computed, or the sign convention for this number. Every one of those choices
is therefore an assumption, listed in [`docs/assumptions.md`](../../docs/assumptions.md) (A-21 to A-24).

## Our R2 (A-21 to A-24)
* **Method (A-21):** exactly R1's method, with only the two bands changed: 0.5–1 keV (soft, PI in [500, 1000) eV) and
  3–7 keV (hard, PI in [3000, 7000) eV). Everything else is R1's: the four exposures (A-01), the event selection and
  regions (A-02 to A-04), PATTERN ≤ 4 (A-07), 10 s bins (A-06), background subtraction (A-08), the same four 100 ks
  windows (A-09; the window placement does not depend on the bands), gap filling (A-10), 1.4× frequency bins (A-11),
  errors (A-12) and the reliability flag (A-13).
* **The R2 value (A-22):** the inverse-variance weighted mean of the reliable binned lags with frequency in
  [7×10⁻⁴, 5×10⁻³) Hz, and its error, as for R1's summary number (A-14). F09 gives only the lower limit.
* **Sign:** as for R1, lag > 0 means the hard band (3–7 keV) lags the soft band (0.5–1 keV).
* **F09's number (A-23, A-24):** taken to use the sign convention of F09's Fig. 3, so T = −6 s means the 0.5–1 keV
  band follows the 3–7 keV band. S = 18 s is taken as 1σ. Both values are given to the nearest second, so their
  rounding uncertainty is δ = 0.5 s.

## Our own spread
Before our R2 value is seen as a comparison, the same code computes R2 under the reference variants used for R1
(A-19), which are choices that F09 does not state:
* all frequency-bin edges moved by −0.10, −0.05, +0.05 and +0.10 of a bin (on our own 1.4× bins; there are no F09 bins here);
* one window of 95, 90 or 80 ks per orbit instead of 100 ks, placed by the A-09 rule;
* the 100 ks window placed at the end of each orbit's usable stretch.

**Our own spread** is the largest |m_v − m| over these variants, where m is our R2 value and m_v the value under a
variant: R2 computed with that variant, from the variant's own reliable bins in the range. The window variants are
binned on the baseline's frequency bins, as R1's were. A variant with no reliable bin in the range is reported and left
out of the spread.

## Comparison rule
With m ± e our R2 value and its error:
* **z_F = (m − T) / √(S² + δ²)**, the difference in units of F09's own error. **This is the main statistic.** Our error
  is not added, because both analyses use the same photons (as for R1).
* z_C = (m − T) / √(e² + S² + δ²), the usual combined-error difference: reported only.
* ρ = e / S: the two errors are called similar if ρ is between 0.67 and 1.5 (as for R1). This tests how the errors are
  computed (A-12), not the lags.

**Outcome**, for R2's "Compared" entry:
* **Agrees:** |z_F| ≤ 1.
* **Agrees, with differences:** 1 < |z_F| ≤ 2. The page states whether |m − T| is within our own spread.
* **Does not agree:** |z_F| > 2.
* **Not covered by the plan:** no reliable bin has a frequency in [7×10⁻⁴, 5×10⁻³) Hz, so m does not exist. The
  values in the sensitivity list below are still reported, but none of them gives an outcome.

**Reported as a fact, not checked:** whether our m is consistent with zero (|m| / e). F09 uses its value to argue that
the iron-L and iron-K features vary together. That interpretation is not part of R2.

## Reported alongside, never replacing the outcome above
* **Sign convention reversed (A-23):** z_F with T = +6 s.
* **Frequency range (A-22):** the weighted mean of reliable bins in [7×10⁻⁴, 1×10⁻²) Hz.
* **Reliability flag:** the weighted mean of all bins in [7×10⁻⁴, 5×10⁻³) Hz, reliable or not.
* **One broad bin:** the lag of a single frequency bin covering [7×10⁻⁴, 5×10⁻³) Hz (phase of the summed cross
  spectrum, at its mean frequency), another reading of "mean lag".
* **PATTERN ≤ 12 (A-07)** and **no background subtraction (A-08):** the two sensitivity tests already listed for R1.
  Background matters more at 3–7 keV, where the source is faint.

Whatever the outcome, R2 does not change because of it. Differences may be explored only with the variants above and
the sensitivity tests in [`docs/assumptions.md`](../../docs/assumptions.md), reported next to R2.

## Order of work
1. **The maintainer reviews this plan.** Changes before step 3 are free and are recorded in
   [`docs/LOG.md`](../../docs/LOG.md).
2. **The explainer writes the code and its tests,** and runs them only on R1's bands and on made-up data, never on
   the R2 bands:
   * `analysis/r2/r2.py`, a DVC stage `r2`. It makes the 0.5–1 and 3–7 keV light curves from the filtered event lists
     with the same selection as the `lightcurves` stage, and computes the lags with the functions of
     `analysis/lags/lags.py` (imported, not copied). It writes the lag–frequency table, `summary.json` (R2, the
     reference variants, the sensitivity list), a figure and `EXPLAIN.md`. It reads no F09 value.
   * `results/r2/compare_r2.py`, a DVC stage `compare_r2`. It reads `summary.json` and F09's two numbers, from a
     section of `params.yaml` that only this stage reads, applies the rule above and writes `results/r2/comparison.json`
     with an `outcome` key, which the status page reads.
   * **Identity test:** given R1's bands, `r2.py` must reproduce the `lightcurves` stage's columns (its column hashes)
     and `analysis/lags/lag_frequency.csv` exactly. Then the only difference between R1 and R2 is the bands.
   * The sign self-test on synthetic light curves, as in the lags stage, and tests of `compare_r2.py` on made-up
     values (never values derived from F09).
   * **No existing stage changes.** The `dvc.lock` checksums of R1's and R3's outputs must stay the same, so their
     tracers do not go stale.
   * `r2.py` refuses to run unless the tag of step 3 exists and HEAD contains it, so R2 cannot be computed by accident
     first. The choices this plan leaves to the code are listed in
     [`analysis/r2/EXPLAIN.md`](../../analysis/r2/EXPLAIN.md).
3. **Registration:** one commit with this plan, the assumptions, the code and the tests, tagged `r2-registered`. The
   maintainer pushes it with its tag and, before the stage is run, records its hash in a GitHub issue. GitHub's push and issue times
   are set by GitHub, not by the explainer; git commit times alone can be set by whoever commits. This plan is a
   dependency of the `r2` stage, so `dvc.lock` ties the result to the plan's version.
4. **Run** `dvc repro compare_r2`. Write the R2 result page, add R2's outputs and comparison to
   [`status.yaml`](../status.yaml), and record the comparison as a tracer (by the explainer, so not independent).
5. **Verification:** a verifier with the generic prompt ([`verification/PROMPT.md`](../../verification/PROMPT.md)) can
   re-run and re-derive R2. R2's definition is in the spec and its assumptions are in `docs/assumptions.md`, which a
   re-derivation may read before comparing.

No recollection of the maintainer, an F09 co-author, about how the R2 number was obtained is used. If one comes up, it
is recorded as an "AY" item in `docs/assumptions.md` and kept out of this plan.

## What this will and will not show
* It shows whether R1's method, applied to F09's R2 bands, gives a mean lag that agrees with F09's −6 ± 18 s, judged
  against F09's error and our own spread.
* It does not show how F09 computed its number, which the paper does not describe.
* It does not make R2 reproduced: that needs an independent re-run and re-derivation that both match.
* The plan, the code and the comparison are all by the explainer. The safeguards: everything is fixed before our value
  exists, the order rests on GitHub's timestamps, the identity test ties R2's code to R1's checked code, and a verifier
  can re-run and re-derive it.
