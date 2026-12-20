# Comparison-code assumptions

Choices the plans left open, made before seeing the explainer's comparison outputs.

## R1 (`results/compare/PLAN.md`)
1. **F09 values (Amendment 2):** frequency, lag and error-bar ends from
   `ai-grok-4.7-2026-11-20`. δ from half the difference of the two readings, floor
   0.5% of the plotted lag-axis range. Both digitisations give range 250 s
   (−50 to 200), so the floor is 1.25 s.
2. **S:** half the length of the AI vertical error bar, `(lag_top − lag_bottom) / 2`.
3. **Bins:** AI horizontal-bar ends. Adjacent segments share ends in that reading.
4. **Rebin rule:** a Fourier frequency on an edge belongs to the upper bin
   (`f_lo ≤ f < f_hi`), as in `analysis/lags/EXPLAIN.md`. An F09 bin with no
   Fourier frequency is not compared.
5. **Frequency used for the A-14 range means:** the F09 point frequency, because
   both spectra are compared on F09's bins.
6. **Which bins enter the weighted means:** compared bins in the frequency range.
   The plan says the means are computed the same way for both spectra on F09's
   bins. Reliability decides which bins *count for the outcome*, not which bins
   enter the summary means. (If this differs from the explainer, it will be
   reported.)
7. **Sign change:** log-linear interpolation of lag versus frequency between
   consecutive compared bins. A single crossing is required.
8. **Same or adjacent pair:** the left-bin indices of the two crossings differ by
   at most 1.
9. **Reference-variant edge shift:** every edge moved by the given fraction of
   the *median* bin width in log frequency (the plan's wording).
10. **Own-spread z:** `(baseline lag − variant lag) / variant lag error`, on bins
    where the baseline re-binned value is reliable.
11. **Our side of the comparison:** the project's baseline spectrum, once the
    checkout is widened and that input is available. The plan names
    `analysis/lags/output/unbinned_cross_spectrum.npz`.

## R2 (`results/r2/PLAN.md`)
12. T = −6 s, S = 18 s, δ = 0.5 s, from the plan and `params.yaml`.
13. Own spread is the largest `|m_v − m|` over the A-19 variants, using each
    variant's own reliable bins.
14. Our side of the comparison is the project's R2 summary, once available.
