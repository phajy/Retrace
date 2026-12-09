# Match criterion for the re-derivation of R1, R2 and R3

Committed before any comparison with the explainer's outputs, code or checksums.
Written on 2026-12-09, before phase 2. The outcome of the re-derivation is this
rule applied to the phase 1 outputs in `outputs/`. If the code is changed after
the first comparison, the outcome stays with these outputs.

## What is being compared

Same raw event lists, same registered parameters. My code is
`verification/2026-12-09-grok-4.7/rederive.py`.

* **R1.** The lag–frequency spectrum between 0.3–1 keV and 1–4 keV: each occupied
  geometric bin's lag, lag error and reliability flag, plus the inverse-variance
  weighted mean of the reliable bins whose mean Fourier frequency lies in
  [7×10⁻⁴, 5×10⁻³) Hz (A-14).
* **R2.** The same spectrum between 0.5–1 keV and 3–7 keV, and the same weighted
  mean (A-21, A-22). That mean is R2.
* **R3.** The summed length, in seconds, of the intersection of the CCD-4 standard
  GTIs and the flare-screen GTIs over the four included exposures (no live-time
  scaling).

Bins are matched by order. Both spectra have 25 occupied bins if the frequency
grid in the lags explanation was followed. A different number of bins is a difference.

## Match

The re-derivation **matches** only if every item below holds. Otherwise it **differs**.

1. **Reliability.** For R1 and for R2, the reliable/unreliable flag agrees in every bin.
2. **Reliable lags.** For every bin that both flag as reliable,
   |lag − lag_explainer| ≤ 0.10 × σ, where σ is the lag error in this phase 1 output.
   A non-finite σ fails the item.
3. **R1 mean.** |mean − mean_explainer| ≤ 0.10 × σ_mean, where σ_mean is the
   inverse-variance error in this phase 1 output, (Σ 1/σ_i²)^(−1/2).
4. **R2.** The same rule as item 3, applied to R2.
5. **R3.** |t − t_explainer| ≤ 1.0 second.

Unreliable lags are reported and do not, on their own, decide the outcome.
A difference smaller than these tolerances still counts as a match; the report
gives the actual differences as well.

## Why this rule

The data are the same and the method is numerical, so a faithful re-derivation
should land well inside the statistical errors. 0.10 of an error bar is the
tolerance named as the pilot's example in `docs/METHODOLOGY.md`. One second on
R3 is enough for floating-point GTI arithmetic and too tight to hide a different
flare bin. This tolerance is not revised after the explainer's numbers are seen.

## What was already visible before this file

The status section and the figure caption at the top of `README.md` were read
while looking for the sections the prompt allows. They quote R1, R2 and R3.
Those quotes were not used as inputs and were not used to choose this tolerance
or to change the code. The calculation uses only the method files and `params.yaml`.
