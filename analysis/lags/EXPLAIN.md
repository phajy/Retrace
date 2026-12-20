# Stage 4 — lags (cross-spectrum, lag–frequency spectrum, coherence)

Script: `lags.py` · parameters: `exposures`, `lightcurves`, `lags` · numbers: `summary.json`, described in
[`RESULTS.md`](RESULTS.md)
· table: `lag_frequency.csv` · figure: `lag_frequency.png` · unbinned spectra: `output/` (DVC-tracked).

## Sign convention (stated in every output)
**lag > 0: the hard band (1–4 keV) lags the soft band (0.3–1 keV). lag < 0: soft lags hard.**
This is the convention of F09 Fig. 3 ("negative lag … indicates the harder flux … changing before
the softer flux"), Z10 and K13. It is computed as lag(f) = arg⟨H*(f) S(f)⟩ / 2πf with numpy's FFT, and
**checked on every run** by a synthetic pair with the hard band delayed by +30 s (see Checks).

## What was done and why
* **Background-subtracted** light curves, net = src − BACKRAT × bkg (A-08, Z10).
* **Segments** (A-09): one **100 ks** window per orbit (4 segments), following Z10 ("4 segments of about
  100 ks"). The flare-screened GTIs from the filter stage are too fragmented to reach the ~1e-5 Hz frequencies of
  F09 Fig. 3 (their lengths are in the filter stage's [`RESULTS.md`](../../reduction/filter/RESULTS.md)). Windows are
  placed to minimise time outside the flare-screen GTIs. The windows chosen, and the time each spends outside the
  flare GTIs, are in [`RESULTS.md`](RESULTS.md).
* **Gaps** (A-10). Stated precisely on 2026-11-21 after the verifier's report ([#6](https://github.com/phajy/Retrace/issues/6)); the method is unchanged.
  * A 10 s bin is a **gap** if it is not entirely inside the CCD-4 standard GTIs (`FRACEXP` < 1). So partly exposed
    bins are gaps too, and their recorded counts are not used.
  * Inside a window, the net counts of every gap bin are replaced by linear interpolation between the nearest fully
    exposed bins (`numpy.interp`), with no added noise. If a window began or ended inside a gap, those bins would take
    the value of the nearest fully exposed bin; this does not happen in the baseline.
  * A window can contain only runs of gap bins at most `max_gap_fill_s` = 200 s (20 bins) long, with fully exposed
    bins on both sides. A longer gap ends the stretch in which a window can be placed.
  * How many gap bins each window has is a result, in [`RESULTS.md`](RESULTS.md).
* For each segment: subtract the mean, rectangular window, numpy `rfft`. Average C = H*S, |S|², |H|²
  over the 4 segments, then over geometric frequency bins with f_hi = 1.4 f_lo (A-11). Stated precisely on
  2026-11-21 after the verifier's report ([#6](https://github.com/phajy/Retrace/issues/6)); the method is unchanged:
  * The Fourier frequencies are j/T for j = 1 to 4999 (T = 100 ks, so 10⁻⁵ to 0.04999 Hz). The zero frequency is
    dropped. The Nyquist frequency (0.05 Hz) is kept in the unbinned spectra saved in `output/` and dropped when
    the spectra are binned.
  * The first edge is just below the lowest Fourier frequency, at 10⁻⁵ × (1 − 10⁻⁹) Hz, so that 10⁻⁵ Hz falls
    inside the first bin despite rounding. Each further edge is 1.4 times the one before, up to the first edge at or
    above the highest Fourier frequency. So the last bin (0.0450–0.0630 Hz) is kept, although it holds only the
    frequencies up to 0.04999 Hz.
  * A frequency on an edge belongs to the upper bin (f_lo ≤ f < f_hi). A bin with no Fourier frequency is skipped
    (one: 1.4–1.96×10⁻⁵ Hz), which leaves 25 bins.
  * The lag of a bin is its phase divided by 2π times the mean of its Fourier frequencies (`f_mean_hz`).
* **Lag error**: Nowak et al. 1999 eq. 16 with the raw coherence, K = 4 × (Fourier frequencies in the bin)
  (A-12). **Coherence**: raw |⟨C⟩|²/(⟨|S|²⟩⟨|H|²⟩), plus the intrinsic coherence and its error from
  `stingray.fourier.intrinsic_coherence` (Vaughan & Nowak 1997 eq. 8). Stingray computes the bias term with
  Ingram 2019's formula, evaluated for an intrinsic coherence of 1 and **not iterated**: the code leaves Stingray's
  default `adjust_bias=False`. Stingray also sets the bias term to zero when K > 500. Iterating it
  (`adjust_bias=True`, Ingram 2019 §5) is not done; a verifier measured its effect ([`RESULTS.md`](RESULTS.md)). Stated precisely on
  2026-11-21 after that verifier's [report](../../verification/2026-11-21-gpt56sol-solo/REPORT.md), which read "bias
  term from Ingram 2019" as the iterated version; the method is unchanged.
  The **Poisson noise level** N of each band is the expected |rfft|² of the counting noise, in the units of this
  unnormalised FFT. For each window, it is the mean per-bin variance (src + BACKRAT² × bkg, in counts) of the fully
  exposed bins, times the number of bins in the window (10 000), so interpolated bins are given that mean variance.
  N is then averaged over the four windows. It differs slightly from the plain sum of the recorded per-bin variances
  (by how much: [`RESULTS.md`](RESULTS.md)). Until 2026-11-21 this file said "the summed per-bin variance", and a code comment
  in `lags.py` still does (found by the verifier, [#6](https://github.com/phajy/Retrace/issues/6)). The comment will be corrected with the next real change to
  this stage, together with the line endings below.
* **Reliability flag** (A-13, *added after the first run, post hoc*): a bin counts as reliable only if
  its intrinsic coherence is defined (powers more than 3σ above the noise) and K ≥ 30. In the first run the analytic
  errors were visibly invalid at the noise floor (an example is in [`RESULTS.md`](RESULTS.md)).
  Unreliable bins are kept in the CSV (column `reliable` = 0) and shown as open grey symbols.

## Results
In [`RESULTS.md`](RESULTS.md): the lag–frequency spectrum, the coherence, and a description of the publication's figure next to ours. They
are kept out of this file, so that a re-derivation can read the method without seeing them
([`verification/method-files.txt`](../../verification/method-files.txt)).

## Raw and intrinsic coherence, in plain language (added for [question #4](https://github.com/phajy/Retrace/issues/4))
Both measure how closely the two bands vary together at a given frequency: 1 means one band is a delayed,
rescaled copy of the other, 0 means they are unrelated.
* The **raw** coherence uses the measured spectra, which include Poisson counting noise. The noise is independent
  in the two bands, so it lowers the raw coherence wherever it is a large part of the measured power.
* The **intrinsic** coherence subtracts the expected noise first, (|⟨C⟩|² − b²) / ((⟨|S|²⟩ − N_S)(⟨|H|²⟩ − N_H)),
  so it describes the source. Stingray leaves it undefined when either power is less than 3 N/√K above its noise level N.
* They are used for different things. The lag error uses the **raw** coherence (Nowak et al. 1999), because the
  noise also makes the measured phase uncertain. The reliability flag (A-13) uses whether the **intrinsic** coherence is defined.

Facts about the two coherences in this data set are in [`RESULTS.md`](RESULTS.md).

## Checks run (every run; results in `summary.json`)
* **Sign and units self-test:** white-noise pair, hard band delayed by +30 s, 4 × 100 ks of 10 s bins:
  recovered median +29.8 s over 1e-4–3e-3 Hz → **passed** (tolerance 1 s). A sign error would give −30 s.
* **Independent implementation:** Stingray 2.3.2 `AveragedCrossspectrum.from_lc_iterable` on the same
  segments gives the same lag at every Fourier frequency, to rounding (the largest difference is in `summary.json`)
  → **passed**.
  The stage exits with an error if either check fails.
* **Red-noise leakage diagnostic (reported, not pass/fail; M-02):** with a steep (∝ f⁻²) PSD and 32
  segments the method recovers 0.92 of an injected 30 s lag. |Lag| is biased low by leakage.
  F09/Z10/K13 used the same method, so this does not affect the like-for-like comparison, but it matters for interpretation.

### Failed attempt (kept per the honesty rules)
The first version of the self-test used *red-noise* light curves with a 1 s tolerance. It recovered 28.3 s and
the stage failed. Diagnosis (white vs red noise, 4 vs 32 segments) showed a real leakage bias, not scatter
or a sign/unit bug. The pass/fail test now uses white noise, and the red-noise result is reported every run.

## Open concerns and next sensitivity tests (in priority order)
1. **End-of-orbit flares inside the windows.** In 0401 and 0301 the scaled background flares strongly near the end
   of the orbit, comparable to the source in the hard band (times and rates in [`RESULTS.md`](RESULTS.md)). Background subtraction removes
   it to first order, but scaling errors would leave flare variability in the light curves. Tests:
   `timing_gti: flare_gti` (short segments), and shorter or unequal windows that stop before the end-of-orbit flares.
   Check request #1 tested switching background subtraction off (`results/checks/issue-1/RESULT.md`); its result is
   in [`RESULTS.md`](RESULTS.md).
2. **PATTERN ≤ 12** for timing (Z10 says patterns were relaxed for timing) — `lightcurves.pattern_max=12`.
3. **Frequency binning factor 2.4** (literal reading of Z10) — `lags.freq_bin_factor=2.4`.
4. No background subtraction; 20 s bins; gap filling by segment mean.
5. Timmer & König simulations with the measured PSD for errors and bias (as in Z10 §5.3).

## Known minor issue (found by a verifier)
`lag_frequency.csv` mixes line endings. The three `#` comment lines end in `\n`, but Python's `csv` writer ends
the column-header and data rows in `\r\n`. No number is affected. It was found during the independent re-run of
2026-11-19 ([#2](https://github.com/phajy/Retrace/issues/2)). The fix (`lineterminator="\n"` in `lags.py`) changes
the file's checksum, so it will be made with the next real change to this stage. The code comment about the Poisson
noise level (above, [#6](https://github.com/phajy/Retrace/issues/6)) will be corrected at the same time.
