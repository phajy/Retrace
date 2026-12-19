# Match criterion for the re-derivation

Written after phase 1 outputs existed and before any explainer output, code, result page or status page was opened.

The data are the same archive files, so a correct independent implementation of the written method should agree closely. Differences from rounding of printed tables are ignored if the full-precision values meet the tests below.

## R3
R3 matches if the re-derived `gti_total_ks` and the explainer's `totals.gti_total_ks` differ by at most **0.010 ks** (10 s). The quantity is a sum of GTI lengths, so it should not depend on light-curve noise.

## R1
R1 matches only if all of the following hold:
1. Both tables have the same number of frequency bins, and each bin's `f_lo_hz`, `f_hi_hz` and `f_mean_hz` agree to 1e-9 Hz.
2. The `reliable` flag is the same in every bin.
3. For every reliable bin, `|lag_rederived - lag_explainer| <= 0.10 * lag_err_explainer`.
4. The high-frequency mean lag (reliable bins with `f_mean_hz` in `[7e-4, 5e-3)`) differs by at most `0.10 * err_explainer`.

Unreliable-bin lags are reported but are not part of the match test, because the written method says their analytic errors are not valid at the noise floor.

## R2
R2 matches if `|R2_rederived - R2_explainer| <= 0.10 * err_explainer`, using the inverse-variance weighted mean of reliable binned lags with `f_mean_hz` in `[7e-4, 5e-3)`. The error on that mean must also satisfy `|err_rederived - err_explainer| <= 0.10 * err_explainer`.

## Outcome words
- **matches**: the tests above hold.
- **differs**: the comparison could be made and at least one test failed.
- **could not complete**: a required input or output was missing.

If a later change is made to the re-derivation code, the outcome is still judged on these first-phase outputs.
