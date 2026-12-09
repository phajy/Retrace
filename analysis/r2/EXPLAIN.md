# Stage r2 — R2, the mean lag between 0.5–1 keV and 3–7 keV above 7×10⁻⁴ Hz

Script: `r2.py` (tests: `test_r2.py`, run first by the stage) · parameters: `exposures`, `lightcurves`, `lags`, `r2`
· plan: [`results/r2/PLAN.md`](../../results/r2/PLAN.md) · numbers: `summary.json` · table: `lag_frequency.csv`
· figure: `lag_frequency.png` · light curves and unbinned spectra: `output/` (DVC-tracked), column hashes:
`content_hashes.json`.

## Status
Written by the explainer (Claude Opus 5.5 in Claude Code) on 2026-12-09, with the code and before R2 was computed
([`PLAN.md`](../../results/r2/PLAN.md), step 2). This file holds no R2 number. Until the stage has run there is no
`summary.json`; after that, the numbers are in `summary.json`, the comparison is in
[`results/r2/comparison.json`](../../results/r2/), and both are reported on the R2 result page.

## Sign convention (stated in every output)
**lag > 0: the hard band (3–7 keV) lags the soft band (0.5–1 keV). lag < 0: soft lags hard.** The same convention as
R1 and F09 Fig. 3, computed by the same code (`lags.averaged_spectra`, `lags.bin_spectra`). It is checked on every run
by the lags stage's synthetic self-test, and in `test_r2.py` through this stage's own assembly of the two bands (a
made-up pair with the hard band delayed by 30 s gives +30 s; with the soft band delayed, −30 s).

## What it does and why
R2 is **R1's method with only the two bands changed** (A-21): 0.5–1 keV (PI in [500, 1000) eV) and 3–7 keV (PI in
[3000, 7000) eV), from F09's Supplementary Information. So the code that made R1 is imported, not copied:

| Step | Code used |
|---|---|
| Exposure fractions of each 10 s bin | `lightcurves.overlap` |
| Light curves (PATTERN ≤ 4, PI in [lo, hi) eV, 10 s bins over the standard GTIs) | the binning loop of `lightcurves.main`, followed step by step |
| Windows, gap filling, background subtraction, noise level | `lags.choose_segments`, `lags.fill_gaps` and the segment loop of `lags.main`, followed step by step |
| Cross spectrum, 1.4× bins, lags, errors, coherence, reliability flag | `lags.averaged_spectra`, `lags.bin_spectra` |
| Sign self-test, Stingray cross-check | `lags.self_test`, `lags.stingray_check` |
| Reference variants (A-19) | `compare.reference_specs`, `compare.shift_edges`, `compare.per_bin`, `compare.usable_mask` |

The two loops held inline in `lightcurves.main` and `lags.main` are the only code written again here. That is why the
identity check below exists.

The steps of `r2.py`:
0. **Registration guard.** It refuses to run unless the git tag `r2-registered` exists, points at a commit that holds
   `results/r2/PLAN.md` and `analysis/r2/r2.py`, and is an ancestor of HEAD. This stops R2 being computed by accident
   (for example by a plain `dvc repro`) before the plan, the code and the tests are committed. It guards against
   accidents only: the order of events rests on GitHub's timestamps ([`PLAN.md`](../../results/r2/PLAN.md), step 3).
   A clean clone has the tag once the maintainer has pushed it (`git fetch --tags` gets it otherwise).
1. **Identity check.** Given R1's bands (`lightcurves.bands_kev`), the same code must reproduce, exactly:
   * the column hashes of the lightcurves stage (`analysis/lightcurves/content_hashes.json`);
   * the lags stage's unbinned cross spectrum (`analysis/lags/output/unbinned_cross_spectrum.npz`, every array equal);
   * the data rows of `analysis/lags/lag_frequency.csv`, as text;
   * the three weighted means in `analysis/lags/summary.json`, as numbers;
   * `compare.per_bin` on the baseline edges must also give `lags.bin_spectra`'s rows (to 1e-12), so the variants use
     the same binning as the baseline.

   The result goes into `summary.json` (`identity_check`), and the stage stops if any part fails. This is why the
   stage depends on the lightcurves and lags outputs: if R1's method changes, R2 is recomputed and the identity
   checked again.
2. **Light curves in the R2 bands** from the filtered event lists, written to `output/` in the lightcurves stage's
   layout. The columns keep the names `SRC_SOFT`, `BKG_SOFT`, `SRC_HARD`, `BKG_HARD`, and the header keywords
   `E_SOFT` and `E_HARD` give the bands.
3. **Spectra and lags** exactly as for R1: the same four 100 ks windows (A-09; their placement depends only on the
   exposure and flare-screen times, not on the bands), background subtraction (A-08), 1.4× bins (A-11), errors (A-12)
   and the reliability flag (A-13).
4. **R2** (A-22): the inverse-variance weighted mean of the reliable binned lags with mean frequency in
   [7×10⁻⁴, 5×10⁻³) Hz, by the rule of R1's summary number (A-14). If no reliable bin lies in the range, R2 is `null`.
   The comparison then has the outcome "not covered by the plan".
5. **Reference variants and our own spread** (A-19), and the sensitivity values PLAN.md lists (below).

## Choices the plan leaves to the code
* **The value under a variant**, m_v, is R2 computed with that variant: the weighted mean of the variant's own
  reliable bins whose own mean frequency is in the range. A variant with no such bin is listed in
  `own_spread.left_out_no_reliable_bin` and left out of the spread. R1's calibration (`compare.py --calibrate`) used a
  different rule for its high-frequency means: the bins where the baseline was reliable. For R2, the plan's wording
  ("the value under a variant", "a variant with no reliable bin in the range") points to the variant's own flag.
* **Bins for the window variants:** the 95, 90 and 80 ks windows, and the 100 ks window at the end, are binned on the
  baseline's 1.4× edges (from the 100 ks Fourier grid), as R1's reference variants were. On their own grids, the
  edges would differ from the baseline's by an amount that is not a choice under test.
* **Edge variants:** every baseline edge moved by −0.10, −0.05, +0.05 or +0.10 of the bin width in log frequency
  (`compare.shift_edges`).
* **Our own spread** = the largest |m_v − m| over the variants with a value, with the variant that gives it.
* **Sensitivity values** (each reported alongside R2, never replacing it):
  * `f_range_alt`: the same weighted mean over [7×10⁻⁴, 1×10⁻²) Hz (`r2.f_range_alt_hz`).
  * `all_bins_reliable_or_not`: over [7×10⁻⁴, 5×10⁻³) Hz without the reliability flag. Bins with a zero error, which
    happens when the raw coherence is 1 or more, still cannot be weighted and are left out, as in R1's rule.
  * `one_broad_bin`: `compare.per_bin` on [7×10⁻⁴, 5×10⁻³) Hz. This is the phase of the cross spectrum averaged over
    every Fourier frequency in the range, divided by 2π times their mean frequency, with the usual error and flag. The
    analytic error assumes the phase is constant across the bin, so this value is a second reading of "mean lag",
    not a better one.
  * `pattern_max_12` (A-07): light curves rebuilt with PATTERN ≤ 12 (the filter stage keeps PATTERN ≤ 12). The windows
    are the same, because their placement does not use the counts.
  * `background_subtract_false` (A-08): the same light curves without background subtraction. The noise level is
    then the source counts alone.
* **Output format:** the lag table has R1's columns and number format (6 significant figures). It also has R1's line
  endings: comment lines end in LF, table rows in CRLF (Python's `csv` default). That quirk is kept so that the
  identity check can compare the table text, and is listed for the next change of the lags stage.

## Checks
**Every run** (the stage stops if one fails): `test_r2.py` first (below); then the registration guard, the identity
check, the sign self-test (`lags.self_test`: a synthetic pair with the hard band delayed by +30 s must give +30 s ± 1 s)
and the Stingray cross-check (our unbinned lags equal Stingray's `AveragedCrossspectrum` on the same segments).

**`test_r2.py`** runs on R1's bands and on made-up light curves, never on the R2 bands:
* the identity check;
* a full `r2.run` with R1's bands into a temporary folder. Every output is written, the column hashes and lag table
  are R1's, the "R2 value" for R1's bands is R1's 7×10⁻⁴–5×10⁻³ Hz weighted mean (and the alternative range gives
  R1's 7×10⁻⁴–1×10⁻² Hz mean), and the summary is valid JSON in the layout `compare_r2.py` reads. That stage
  refuses this summary because it is a labelled test run;
* the window variants equal `compare.segmented_spectrum`, the spectra of R1's reference variants;
* the sign test through this stage's own band assembly (+30 s and −30 s);
* the weighted mean on hand-made rows;
* the registration guard on throw-away git repositories: it refuses with no tag, a tag on a commit without the plan
  and code, or a HEAD that does not contain the tag; it accepts HEAD at the tag or after it;
* `r2.py` never names the `compare_r2` params section, which holds F09's numbers, or an `f09_` key.

**Run by the explainer before registration (2026-12-09).** These are not verification:
* `test_r2.py`: 36 checks, all passed. `results/r2/test_compare_r2.py`: 31 checks, all passed.
* `python analysis/r2/r2.py` with no tag stopped at the guard, before reading anything ("R2 is not registered yet:
  there is no git tag r2-registered").
* A full run with R1's bands into a scratch folder outside the repository rendered the figure for a layout check. It
  was not kept.
* `dvc status` listed only the two new stages, `r2` and `compare_r2`, as changed. No existing stage changed, so the
  `dvc.lock` checksums of R1's and R3's outputs are the same.

## For a verifier
* **Re-run:** from a clean clone with the tag (`git fetch --tags`), run `dvc repro compare_r2` with the venv active.
  This needs the raw data from HEASARC, as for R1.
* **Re-derive:** R2's definition is in the [spec](../../docs/pilot-1h0707-lags.md) and its assumptions are A-21 to
  A-24 in [`docs/assumptions.md`](../../docs/assumptions.md). Both may be read before comparing.
