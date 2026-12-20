# Match criterion (committed before any comparison)

Written after phase 1 outputs existed and before the checkout was widened, before
any explainer output, comparison plan, result page or status page was opened.

The data are the same archive files. Remaining differences should come from
implementation choices, not from a different data set. A result **matches** only
if every numbered condition below holds. Anything else is **differs**. Numbers
are compared at full stored precision, then reported with the differences.

## R3 (re-derived)

1. `gti_total_ks` differs from the explainer's `totals.gti_total_ks` by less than
   0.001 ks (1 s).
2. Each of the four included exposures differs by less than 0.001 ks in its
   contribution, if the explainer records per-exposure values.

## R1 (re-derived)

1. The lag table has the same number of frequency bins, and the same empty-bin
   skip (one skipped bin).
2. The `reliable` flag agrees for every bin.
3. For every reliable bin, `|Δ lag| < 0.10 × σ_explainer`, where `σ_explainer` is
   the explainer's lag error for that bin. (Same data: differences should be
   small compared with the error bars.)
4. For every reliable bin, the lag errors agree to 1% relative, or 0.05 s,
   whichever is larger.
5. The high-frequency mean (`high_freq_mean_lag`) differs by less than
   `0.10 × σ_explainer` of that mean, and uses the same set of bins.

Unreliable-bin lags are reported but do not decide the match: the analytic
errors are not trusted there (A-13).

## R2 (re-derived)

1. The R2 lag table has the same number of bins and the same `reliable` flags.
2. For every reliable bin, `|Δ lag| < 0.10 × σ_explainer`.
3. The R2 value (`r2` in the summary: inverse-variance weighted mean of reliable
   bins with mean frequency in `[7×10⁻⁴, 5×10⁻³)` Hz) differs by less than
   `0.10 × σ_explainer`, and uses the same bins.

## Compared with the paper (own code)

These checks ask whether my comparison code, written from the named plans, gives
the same numbers and the same outcome as the explainer's comparison outputs.

### R1 compared (`results/compare/PLAN.md`)

1. The outcome category (the plan's primary registered rule, and any amendment
   the plan says is the current main rule) is the same.
2. Every per-bin comparison statistic the plan defines (for example z, or the
   spread-based statistic) agrees to 0.01 in absolute value, or 1% relative,
   whichever is larger.
3. The published-side values my code uses (digitised frequencies and lags, after
   the plan's averaging or vector-reading rule) agree with the explainer's
   combined published values to the plan's digitisation uncertainty.

### R2 compared (`results/r2/PLAN.md`)

1. The outcome category is the same.
2. The compared R2 value and its uncertainty agree with the explainer's
   comparison inputs to 0.01 s.
3. The numerical comparison statistic(s) the plan defines agree to 0.01 in
   absolute value, or 1% relative, whichever is larger.

## Re-run

A re-run **matches** when every committed pipeline output named in
`verification/README.md` agrees: `dvc.lock` checksums for non-FITS products, and
FITS data-column hashes (`content_hashes.json`) for FITS products. Any
difference, however small, is reported with numbers. A checksum mismatch caused
only by FITS headers or by the known CSV line-ending quirk is still reported;
the FITS content hashes decide those files.
