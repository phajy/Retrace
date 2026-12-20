# Stage 4 — lags: results

The numbers this stage measured, from `summary.json` and `lag_frequency.csv`. The method is in
[`EXPLAIN.md`](EXPLAIN.md). The numbers are kept out of that file, so that a re-derivation can read the method without
seeing them ([`verification/method-files.txt`](../../verification/method-files.txt)). Moved here from `EXPLAIN.md` on
2026-12-09, unchanged.

**Processing:** the numbers below are from the archive's 2024 processing (SAS 21.0.0), re-run on 2026-12-20, except where a section says it is on the 2019 processing (SAS 18.0.0; the tag `pps-2019` holds those outputs). How far the change moved each number is in
[`results/checks/processing-2024/`](../../results/checks/processing-2024/RESULT.md).

**lag > 0: the hard band (1–4 keV) lags the soft band (0.3–1 keV). lag < 0: soft lags hard.**

## Windows and gaps
* Only 0101 (121.6 ks) has any freedom: its window starts 4.1 ks in, avoiding the opening flare. The other exposures
  are 101.8–104.0 ks long, so their windows include most of their flaring periods (time outside the flare GTIs: 0.8,
  23.7, 31.1, 26.7 ks for 0101, 0201, 0301, 0401).
* In 0401 (~78–102 ks) and 0301 (~82–104 ks) the scaled background reaches ~1 c/s in 0.3–10 keV, comparable to the
  source in the hard band.
* The standard-GTI breaks inside each exposure are 0–70 s (A-10).
* In the baseline the four windows have 11, 6, 2 and 3 gap bins: 5, 5, 2 and 3 of them are partly exposed, and 6, 1,
  0 and 0 have no exposure at all.
* Keeping the counts of partly exposed bins instead, as a verifier's phase 1 code did, moves two reliable bins and the
  0.7–5 mHz mean by 0.10–0.16σ ([#6](https://github.com/phajy/Retrace/issues/6)).

## Poisson noise level
On the 2019 processing (not recomputed; the gap bins are the same): N is 3.6×10⁻⁴ (soft) and 3.8×10⁻⁴ (hard) higher than the plain sum of the recorded per-bin variances.

## Lag–frequency spectrum (facts; baseline parameters; see `summary.json` and `lag_frequency.csv`)
* Reliable bins span 2.45e-4 – 3.66e-3 Hz.
* Lags are positive (hard lags soft) at low frequency: +210 ± 32 s at 2.45e-4 Hz and +91 ± 29 s at 3.45e-4 Hz.
  The weighted mean over the reliable bins in 1e-4–5e-4 Hz is **+82 ± 15 s** (3 bins). Below 2.45e-4 Hz all
  bins are flagged (K < 30). Between 6.5e-5 and 1.75e-4 Hz their point estimates are +105 to +163 s (errors 53–170 s).
  The lowest four bins (1e-5 to 4.5e-5 Hz, K = 4–8) scatter from −1330 to +453 s (errors 200–1200 s).
* The lag changes sign (positive → negative) at **5.9e-4 Hz** (log-linear interpolation between bins).
* Lags are negative (soft lags hard) from 6.8e-4 to 3.7e-3 Hz. The most negative reliable bin is
  **−31.6 ± 8.0 s at 1.34e-3 Hz**. The weighted mean over the reliable bins in 7e-4–5e-3 Hz is **−16.9 ± 3.4 s** (5 bins).
* The intrinsic coherence is 0.72–0.98 from 1e-5 to 2.6e-3 Hz and 0.55 ± 0.15 at 3.7e-3 Hz. Above ~4e-3 Hz
  the powers are too close to the Poisson noise for the coherence to be defined.

## First run
In the first run the analytic errors were visibly invalid at the noise floor (e.g. "−12.9 ± 1.6 s" at 39 mHz, where
γ²_raw ≈ 6e-4). This is why the reliability flag (A-13) was added, post hoc.

## Raw and intrinsic coherence
The two are defined in [`EXPLAIN.md`](EXPLAIN.md).

Facts on the 2019 processing (from [`results/answers/issue-4/coherence_noise.json`](../../results/answers/issue-4/coherence_noise.json), not recomputed):
* Below ~3e-4 Hz the source power is 68–4500 times the noise, and the two coherences agree to within 0.02.
* At higher frequencies the raw coherence falls (0.51 at 9.6e-4 Hz, 0.03 at 3.7e-3 Hz), while the intrinsic
  coherence stays at 0.72–0.91 up to 2.6e-3 Hz. The fall of the raw coherence there is mostly counting noise.
* Where the power is only 1.2–3 times the noise (1.3e-3 to 3.7e-3 Hz), the intrinsic coherence depends strongly on
  the noise level. Recomputed with both noise levels 5% lower or higher, it ranges from 0.86 to 0.96 at 1.34e-3 Hz,
  0.68 to 1.02 at 2.6e-3 Hz, and 0.40 to 0.83 at 3.7e-3 Hz. Below 1e-3 Hz it moves by at most 0.016.
* Noise-level check: above 1e-2 Hz, where the source adds little power, the measured power over the predicted noise
  averages 0.98 (soft) and 1.00 (hard), with a range of 0.95–1.03. So the noise level is right to about 2%. The
  intrinsic-coherence error bars (Vaughan & Nowak 1997 eq. 8) assume high powers, so they do not include this.

Iterating the bias term (`adjust_bias=True`, Ingram 2019 §5) changes a reliable bin's intrinsic coherence by up to
0.005, and no lag, lag error or reliability flag (a verifier's check,
[report](../../verification/2026-11-21-gpt56sol-solo/REPORT.md)).

## Comparison with the publication (descriptive only; written before the formal comparison)
*The formal comparison, the `compare` stage, was run on 2026-11-20: [result](../../results/compare/RESULT.md). This
section was written before it, on the 2019 processing, and is kept as it was.*

F09 (text and Fig. 3 caption): positive lags at low frequency; negative above ~0.6 mHz (caption: 7e-4 Hz);
"the soft reflection dominated band follows the hard powerlaw dominated one by about 30 s".
* The **shape and sign** match that description: positive at low frequency, sign change at 5.9e-4 Hz,
  negative above.
* **Magnitude:** our most negative bin (−31.7 ± 8.1 s) is consistent with "about 30 s". The weighted mean
  over 7e-4–5e-3 Hz (−16.8 ± 3.4 s) is smaller in magnitude. We don't know how F09 got "about 30 s"
  (peak or average, and over which range). **This is not yet a reproduction claim.** That needs a
  bin-by-bin comparison with digitised Fig. 3 points and the sensitivity tests below.
* Z10 describes its Fig. 18 as hard lagging soft by "about 150 seconds" below ~5e-4 Hz. Our reliable bins there
  are +91 to +211 s (mean +81 ± 15 s). The comparison is again pending digitisation.

## Check values
* Stingray cross-check: the largest |difference| from our lags is 1.4e-12 s (4e-13 s on the 2019 processing).
* **Check request #1** (`results/checks/issue-1/RESULT.md`): switching background subtraction off, which leaves the
  whole background including the end-of-orbit flares in, moves no reliable bin by more than 0.34σ (on the 2019 processing). The flares do not
  affect the result at that level.
