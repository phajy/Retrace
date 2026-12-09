# Verification report, 2026-12-09

## 1. Results, checks, commit, who

| Result | Check | Outcome |
|---|---|---|
| R1, R2 and R3 | re-run | **matches** |
| R1, R2 and R3 | re-derived, from the raw archive files | **matches** |
| R2 compared with Fabian et al. 2009 | compared, own code from `results/r2/PLAN.md` | **matches** (same numbers and the same outcome) |

Commit checked: `94aec27e76a30a97e69366537d806a8e5204c2a3` ("Prepare the record for the first verification of R2").

Date: 2026-12-09. Verifier: Grok 4.7 Extra High in Cursor, one session, no sub-agents. Branch: `verification/2026-12-09-grok-4.7`.

Phase 1 of the re-derivation (code, outputs, assumptions and the match criterion) is commit `fca0b0b5e21afb668bbd397e78bb43cfdc45a0ae`, made before any comparison with the explainer's outputs. The re-derivation code was not changed after that comparison. The outcome below is that version.

The comparison with the paper, under the registered rule, is **agrees, with differences**. That is the scientific outcome. The check named "compared" matches because this session's comparison code produces the explainer's comparison numbers.

## 2. Access, and what had already been seen

Clean clone of the named commit in an empty folder. The explainer's conversation was not available. This session had not seen the project before it started.

Set-up requires `verification/README.md` and `README.md`. Both quote earlier results:

* `verification/README.md` records previous checks of R1 and R3 at older commits, including a re-derivation that differed by 0.10–0.16 of an error bar.
* `README.md` lines 1–73 sit above the sections a re-derivation is allowed to read. They were read while locating those sections. They quote R1 (including +211 ± 32 s, a sign change at 5.9×10⁻⁴ Hz, and −31.7 ± 8.1 s), R3 (328.6 ks) and R2 (−28.1 ± 17.1 s against −6 ± 18 s).

Those quotes were not used as inputs. The phase 1 code was written from the method files listed in the reading log, and the match rule was fixed before the explainer's output files were opened. The limit is recorded in `CRITERION.md`.

## 3. Environment

macOS 26.7.3 (build 25G342), arm64. Homebrew Python 3.15.2. DVC 3.67.1 (Homebrew). Virtual environment `.venv`, packages from `requirements.lock`: numpy 2.5.5, scipy 1.18.1, astropy 8.0.3, stingray 2.3.2, matplotlib 3.11.2, PyYAML 6.0.3. This is the environment named in the README for the explainer run.

The re-derivation uses NumPy, Astropy (FITS and WCS), PyYAML, and Stingray only for `stingray.fourier.intrinsic_coherence` with `adjust_bias=False`.

## 4. What was run

Start: 2026-12-09T19:21:52Z. Phase 1 commit `fca0b0b`: 2026-12-09T19:50:23Z. Re-run: 2026-12-09T19:52:07Z to 19:52:44Z (`elapsed_ms` 37204).

```bash
git clone https://github.com/phajy/Retrace.git . \
  && git checkout -b verification/2026-12-09-grok-4.7 94aec27
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.lock
dvc update -R reduction/raw
git diff --stat reduction/raw          # empty
# phase 1, before any comparison with the explainer's outputs
python verification/2026-12-09-grok-4.7/rederive.py
# re-run, after the phase 1 commit, venv already active
dvc repro
git status --short
dvc status
dvc metrics show
# comparison, after results/r2/PLAN.md and before results/r2/compare_r2.py
python verification/2026-12-09-grok-4.7/compare_r2_own.py
```

The virtual environment and `dvc update` were done once, earlier in the session, and used for both the re-derivation and the re-run. `git diff --stat reduction/raw` was empty: the HEASARC downloads match the recorded checksums. No step failed, and no pipeline file or parameter was changed.

`dvc repro` executed `filter`, `lightcurves`, `lags` and `r2` (including `test_r2.py`). It skipped `figures`, `compare_calibration`, `compare`, `compare_r2` and `status` as unchanged after those runs. Afterwards `dvc status` reported "Data and pipelines are up to date." `git diff` against the commit was empty, so the regenerated git-tracked outputs, including both `content_hashes.json` files, are identical to the committed ones. The import stages printed a frozen-stage warning and did not change.

The README comment on `dvc repro` lists stages through `compare` and does not mention `r2`. The command itself, with no target, also runs `r2` and `compare_r2`, which are in `dvc.yaml` at this commit. The tag `r2-registered` (`10ae027`) was present after the clone.

## 5. What was compared, with numbers

### Re-run

The pipeline's own rerun prints the committed summaries, and the git diff is empty.

* R3, `totals.gti_total_ks`: 328.5938048570752 ks.
* R1 high-frequency mean, reliable bins in [7×10⁻⁴, 5×10⁻³) Hz: −16.789131939569263 ± 3.3553378354805523 s, 5 bins.
* R2: −28.119023369848478 ± 17.09599445145172 s, 2 bins.

### Re-derived

Criterion, committed in `CRITERION.md` before the comparison: the same reliability flags; every reliable lag within 0.10 of its phase-1 error bar; the R1 and R2 inverse-variance means within 0.10 of their phase-1 errors; R3 within 1.0 second. The phase-1 outputs are `outputs/rederive.json`, `outputs/r1_lag_frequency.csv` and `outputs/r2_lag_frequency.csv`.

| Quantity | Phase 1 | Explainer | Difference |
|---|---:|---:|---:|
| R3 (ks) | 328.5938048570752 | 328.5938048570752 | 0 s |
| R3 per exposure (s), 0101 / 0201 / 0301 / 0401 | 110326.78827440739, 76283.8419520855, 68593.13636744022, 73390.03826314211 | same four values | 0 |
| R1 mean, 7×10⁻⁴–5×10⁻³ Hz (s) | −16.789131939569263 ± 3.3553378354805523, 5 bins | same | 0 |
| R1 mean, 7×10⁻⁴–1×10⁻² Hz (s) | −16.789131939569263 ± 3.3553378354805523, 5 bins | same | 0 |
| R1 low-frequency mean, 1×10⁻⁴–5×10⁻⁴ Hz (s) | 81.48488566416749 | 81.48488566416749 | 0 |
| R1 low-frequency mean error (s) | 15.28561865755105 | 15.285618657551048 | 1.78×10⁻¹⁵ |
| R1 most negative reliable bin | −31.679741123563655 ± 8.058573330967949 s at 1.335×10⁻³ Hz | same | 0 |
| R2 (s) | −28.119023369848478 ± 17.09599445145172, 2 bins | same | 0 |

Both lag tables have 25 occupied bins. Reliability flags agree in every bin: 9 reliable for R1, 6 for R2. The R2 bins inside [7×10⁻⁴, 5×10⁻³) Hz agree at full precision (edges, mean frequency, K, lag, lag error, raw coherence, intrinsic coherence), including the three unreliable bins in that window. The two that enter R2 are −39.634874126337785 ± 23.350276645140326 s at 9.55×10⁻⁴ Hz and −14.813596783252022 ± 25.099115546444484 s at 1.335×10⁻³ Hz.

The committed CSVs store floats with 6 significant figures (`f"{v:.6g}"` in `analysis/lags/lags.py`). Read at that precision, every shared column agrees: frequencies, counts, K, lag, lag error, raw coherence, intrinsic coherence and its error, and the flag. Subtracting the rounded CSV from the phase-1 full-precision values gives at most 3.87×10⁻³ s, on an unreliable R1 bin of −1333.22387 s whose error is 1204 s. That is the table's rounding. It is far inside 0.10 of an error bar.

The low-frequency error differs by one unit in the last place of a float64. The mean that uses the same weights agrees exactly. The explainer evaluates the inverse-variance error as `wts.sum() ** -0.5`; phase 1 uses `1/sqrt(sum(w))`. The same weights can differ by one unit in the last place under those two evaluations. The bar is 15.3 s, so 0.10 of it is 1.5 s. This quantity is also outside the pre-committed rule, which names the 7×10⁻⁴–5×10⁻³ Hz mean.

Source RAW coordinates, flare time inside each window (800, 23700, 31400 and 26600 s), gap counts (11, 6, 2, 3, of which 5, 5, 2, 3 are partial and 6, 1, 0, 0 have no exposure), BACKRAT (1) and the GTI intersections agree exactly. The quoted offset from RA_OBJ differs by 6.6×10⁻⁷, 8.8×10⁻⁸, −3.4×10⁻⁶ and −3.1×10⁻⁶ arcsec on the four exposures. The explainer converts the centroid to RA and Dec and applies a small-angle formula; phase 1 reports the tangent-plane distance. The RAW position used for the regions is the same, so the difference does not enter R1, R2 or R3. On 0101 the Y residual of the sky-to-RAW fit differs by 5.6×10⁻¹⁷ pixel (`np.std` of the residuals against the root-mean-square of the residuals). The X residual agrees exactly.

### Compared

`compare_r2_own.py` applies the rule in `results/r2/PLAN.md`. It reads F09's numbers from `params.yaml` (`T = −6 s`, `S = 18 s`, rounding `δ = 0.5 s`) and the r2 summary for the spread and the sensitivity list. The baseline value is the phase-1 value, which equals the summary. The eight reference variants were not recomputed in this session; the plan says the comparison reads them from the summary.

| Statistic | This session | `results/r2/comparison.json` | Difference |
|---|---:|---:|---:|
| z_F = (m − T) / √(S² + δ²) | −1.2283608184030568 | −1.2283608184030568 | 0 |
| z_C | −0.8908227440748376 | −0.8908227440748376 | 0 |
| ρ = e / S | 0.9497774695250956 | 0.9497774695250956 | 0 |
| errors called similar (0.67 ≤ ρ ≤ 1.5) | yes | yes | — |
| \|m − T\| | 22.119023369848478 s | 22.119023369848478 s | 0 |
| own spread | 7.246178756810693 s, from edges moved −0.10 bin | same | 0 |
| \|m − T\| within that spread | no | no | — |
| \|m\| / e (reported, not an outcome) | 1.6447726073905415 | 1.6447726073905415 | 0 |
| sign-reversed z_F (T = +6 s) | −1.8947704321715357 | −1.8947704321715357 | 0 |
| outcome | agrees, with differences | agrees, with differences | — |

z_F for each sensitivity value and each reference variant, computed with the same formula after the comparison file had been read, also differs by 0. Those z_F values were not in the first run of `compare_r2_own.py`, which already contained the outcome, z_F, z_C, ρ, the spread test and the sign-reversed z_F. The outcome is that first run.

\|z_F\| = 1.228 is between 1 and 2, which the plan calls "agrees, with differences". The absolute difference, 22.12 s, is larger than the registered spread, 7.25 s. Two reliable bins enter the mean. ρ is between 0.67 and 1.5, so the plan calls the two errors similar.

## 6. Outcome

* **Re-run: matches.** `dvc repro` regenerated the pipeline and `git diff` is empty.
* **Re-derived: matches** under the criterion in `CRITERION.md`. The differences that exist are a CSV rounding of at most a few milliseconds, a 10⁻⁶ arcsec difference in a diagnostic offset, a 10⁻¹⁶ pixel difference in one fit residual, and 1.8×10⁻¹⁵ s in one summary error.
* **Compared: matches.** Same z_F, same outcome, "agrees, with differences", and the same finding that 22.12 s is outside the 7.25 s spread.

Under the definition in `docs/METHODOLOGY.md`, a result is called reproduced when an independent re-run and an independent re-derivation both match. Both match here for R1, R2 and R3. The comparison with the publication is separate and, for R2, is "agrees, with differences".

## Assumptions

The phase 1 list is `ASSUMPTIONS.md`. In short:

1. CCD-4 standard GTIs are `STDGTI04`, half-open. R3 is their intersection with the flare-screen intervals, with no live-time factor. `EXPOSU04` is not used.
2. The flare screen is the full event list, every CCD, PATTERN == 0, FLAG == 0, PI from 10 000 to 12 000 eV inclusive, counted only inside the CCD-4 GTIs. Bins of 100 s start at the first GTI start. A bin is kept when its rate is strictly below 0.4 counts/s. The flare GTI is the whole kept bin. R3 intersects that list with the standard GTIs. Window placement minimises time outside the kept bins. The earliest 10 s start wins ties within 1 ms.
3. A 10 s bin missing less than 1 µs is fully exposed. Gap runs longer than 20 bins, or a gap that touches either end of a 100 ks window, make the window invalid.
4. Sky distance uses the `REFX*` / `REFY*` tangent-plane WCS at FITS origin 1. The centroid is the mean sky pixel of PATTERN ≤ 4, FLAG == 0, PI 300–10 000 eV, iterated until it moves by less than 0.001 pixel. The circle was taken to include its boundary.
5. `RAWX` and `RAWY` are affine functions of sky X and Y. The background centre is that map of the centroid, shifted by −25 RAWX, mapped back. `BACKRAT` is 1 when a 0.5 arcsec grid of both circles lands entirely on CCD-4 pixels that contain a FLAG == 0 event.
6. Light curves use FLAG == 0, PATTERN ≤ 4 and PI in `[lo, hi)` eV. Gap bins are filled with `numpy.interp`. The mean is then subtracted and `numpy.fft.rfft` is taken, dropping the zero and Nyquist frequencies. The cross spectrum is `conj(H) × S`, averaged arithmetically over the four segments and then over the bin.
7. Frequency edges start at 10⁻⁵ × (1 − 10⁻⁹) Hz and step by 1.4. A frequency on an edge belongs to the upper bin. The lag is `arg(C) / (2π f_mean)` with no unwrapping. The lag error is the Nowak et al. 1999 formula in A-12. Intrinsic coherence is Stingray's, not iterated. A bin is reliable when that value is finite and K ≥ 30.
8. The Poisson noise is the mean, over fully exposed bins, of `src + BACKRAT² × bkg`, times 10 000, then averaged over the four windows.
9. The weighted mean uses weights `1/σ²` and error `(Σ w)^(−1/2)`, on reliable bins with mean frequency in `[7×10⁻⁴, 5×10⁻³)` Hz. That interval is read from `r2.f_range_hz`. The `compare_r2` block is not an input to the lags.
10. `0511580201` `PNU027` is excluded. The `FBKTSR` files are not read.

## Where the written record was unclear, or differs from the code

* The status text at the top of `README.md` is outside the sections a re-derivation may read, and it contains the results. A reader who opens the README from the start sees them.
* "35″ circle" does not say whether the boundary is included. `filter.py` uses a strict `<`. Phase 1 used `<=`. The RAW centroids and the results still agree.
* The quoted offset from RA_OBJ is a small-angle RA/Dec distance in `filter.py`. The method text gives the offsets (0.7–1.9 arcsec) without the formula. The tangent-plane distance differs in the sixth decimal of an arcsec.
* "Full-field" could have been read as CCD 4 only. Counting every CCD reproduces the stated flare times (0.8, 23.7, 31.4 and 26.6 ks inside the four windows, and 1.2 ks kept on the excluded exposure).
* The pipeline depends on the `FBKTSR` files. `filter.py` reads them for the PPS GTIs and `FLCUTTHR`. The written definitions of R1, R2 and R3 do not use those products. Leaving the files unread still matched R3.
* A-14 names an inverse-variance mean and does not write the formula for its error. Both programs use `(Σ 1/σ²)^(−1/2)`. The two ways of evaluating that power differ by one float64 unit on the low-frequency error.
* R1's frequency window is in A-14 and in `r2.f_range_hz`. It is not a separate key under `lags:` in `params.yaml`. Using `r2.f_range_hz` for both means was the right reading: the stored means agree.
* The lag CSVs are rounded to 6 significant figures. A full-precision subtraction against the CSV measures that rounding. The full-precision record is `summary.json`.
* The comment beside `dvc repro` in the README does not mention the `r2` stage. The command runs it. `analysis/r2/EXPLAIN.md` tells a verifier to fetch the tag; a normal clone already had `r2-registered`.

## Reading log

Verifier: Grok 4.7 Extra High in Cursor. No sub-agent opened a file. Times are UTC.

| Time | File | Why |
|---|---|---|
| 2026-12-09T19:21:52Z | empty workspace | Confirm the folder was empty. Start. |
| 19:22Z | clone at `94aec27` | Set-up. |
| 19:22:14Z | top-level directory names | Find the methodology. No file contents. |
| 19:22–19:23Z | `docs/METHODOLOGY.md`, `verification/README.md`, `CLAUDE.md` | Set-up. The verification README's table quotes older R1 and R3 checks. |
| 19:23Z | `README.md` | The allowed sections start at line 75. Lines 1–73 were read first and quote R1, R2 and R3. |
| 19:23:42Z | headings of the spec, `docs/assumptions.md` and the five `EXPLAIN.md` files | Find sections headed "Results" or "Comparison". |
| 19:24–19:28Z | `docs/pilot-1h0707-lags.md`, `docs/assumptions.md`, `reduction/raw/EXPLAIN.md` | Method. |
| 19:24–19:28Z | `reduction/filter/EXPLAIN.md` lines 1–36 and 60–78 | Method. Lines 37–59 ("Results") not read. |
| 19:24–19:28Z | `analysis/lightcurves/EXPLAIN.md` lines 1–19 and 30–34 | Method. Lines 20–29 ("Results") not read. The checks section quotes one count total. |
| 19:24–19:28Z | `analysis/lags/EXPLAIN.md` lines 1–64, 77–97 and 113–146 | Method. "Results" and "Comparison" not read. The coherence section quotes some coherence values. |
| 19:24–19:28Z | `analysis/r2/EXPLAIN.md` | R2 method. It has no Results or Comparison heading and says it holds no R2 number. |
| 19:24–19:28Z | `dvc.yaml`, `params.yaml`, `requirements.txt`, `requirements.lock` | Stages and parameters. `dvc.lock` was not opened in phase 1. |
| 19:29:07Z | Python and DVC versions | Environment. |
| 19:30–19:40Z | `dvc update -R reduction/raw` | Download the archive files. The diff was empty. |
| 19:32–19:36Z | FITS structure of the excluded `PNU027` event list | Extension names, columns, WCS, `STDGTI04`. |
| 19:33–19:36Z | Stingray 2.3.2 `intrinsic_coherence` and `bias_term` | The library named by the method. |
| 19:46Z | `.gitignore` | Keep the phase 1 commit free of caches and raw data. |
| 19:46:19–19:46:36Z | `rederive.py` run | Phase 1 outputs. |
| 19:50:56Z | the three `summary.json` files | Phase 2 comparison. |
| 19:51:42Z | both `lag_frequency.csv` files | Bin-by-bin comparison. |
| 19:52:07–19:52:44Z | `dvc repro` | Re-run. |
| 19:52Z | `results/r2/PLAN.md` | Comparison plan, before the comparison script. |
| 19:53:46Z | `git status`, `dvc status`, `dvc metrics show` | Re-run result. The metrics file includes the comparison metrics; the printed summary showed error bars and bin counts. |
| 19:54Z | `compare_r2_own.py` | Own comparison. |
| 19:55Z | `results/r2/comparison.json` | Compare that result with the explainer's. |
| 19:55Z | `reduction/filter/filter.py`, the centroid and region section | Explain the offset diagnostic. |
| 19:56Z | `analysis/lags/lags.py` lines 280–314 | Explain the one-ULP error and the `.6g` CSV format. |

`results/r2/compare_r2.py` was not opened.

## Messages, time, tokens

* Start: 2026-12-09T19:21:52Z. End: 2026-12-09T19:57:48Z, when this report was finished. The commit of the report follows that. No message from a person during the work.
* The session does not display a token count or a cost.

## The prompt

The task message, word for word:

```
You are an independent verifier for Retrace, a public proof of concept for checking published science:
https://github.com/phajy/Retrace
You are not the explainer (the agent that did the analysis), and you have not seen its conversations. The
commit you check may contain mistakes, in the code or in the written record. Finding them is the point of
your work. "This did not reproduce" and "these instructions did not work" are useful results.

Commit: 94aec27
Tasks (one per line: result, check, and how):
R1, R2 and R3: re-run.
R1, R2 and R3: re-derived, starting from the raw archive files.
R2 compared with the paper: compared, with your own code written from results/r2/PLAN.md.
Your model and tool: Grok 4.7 Extra High in Cursor

Always do SET-UP and REPORT. Of RE-RUN, RE-DERIVED and COMPARED, do the sections your tasks name.

SET-UP
1. In this empty folder, clone the repository and check out the commit on a new branch:
     git clone https://github.com/phajy/Retrace.git . && git checkout -b verification/<date>-<you> <COMMIT>
   <date> is today's date (YYYY-MM-DD) and <you> is a short name for your model. Record the start time
   (UTC). Do not use files from any other copy of the project, from other branches or from later commits.
2. Read docs/METHODOLOGY.md, verification/README.md and the honesty rules in CLAUDE.md. CLAUDE.md is
   written for the explainer: follow its honesty rules, and where it differs from this prompt, follow this
   prompt. The check types (re-run, re-derived, compared) are defined in docs/METHODOLOGY.md.
3. From now on, keep a reading log: every file you open, when (UTC) and why. You may use sub-agents or parallel
   agents. They are part of you as the verifier and follow every rule in this prompt: each works in its own folder
   or worktree, none opens anything that step 6 forbids before your phase 1 commit, and the reading log says which
   agent opened each file.
4. Do not ask the maintainer about the method. The maintainer may know things that are not in the written
   record (in this pilot, the maintainer is a co-author of the paper being reproduced). Where the record
   leaves a choice open, make your own choice, record it as your assumption and carry on. Ask only about
   practical blockers, such as permissions or downloads.

RE-RUN
5. Follow README.md, "Reproduce it yourself", exactly, in a new .venv inside the clone. If a step fails,
   record the command and its output, make the smallest workaround you can and record that too. Compare
   your outputs with the committed ones as verification/README.md describes. Report every difference,
   however small, with numbers. Never change pipeline code or parameters to make things match.

RE-DERIVED (two phases, in this order)
6. Phase 1, derive. From dvc.yaml, find the pipeline stages the result depends on, from the starting point
   the task names. Until you have committed phase 1 (step 7):
   * Read only the method: README.md (only the sections "How it works", "Pipeline", "Reproduce it
     yourself" and "Repository map"), the analysis specification in docs/, docs/assumptions.md,
     params.yaml, dvc.yaml, and each of these stages' EXPLAIN.md, skipping sections headed "Results" or
     "Comparison".
   * Do not open the explainer's code for these stages, their committed outputs (summary.json,
     content_hashes.json, tables, figures, the checksums in dvc.lock), docs/LOG.md, or anything under
     results/ or verification/ other than verification/README.md and verification/PROMPT.md.
   * Search only within the files the first point allows, verification/README.md, verification/PROMPT.md
     and your own files: no search of the whole repository, and no codebase search or index from your tool.
   * Do not run the explainer's pipeline (dvc repro). You may download the inputs it names (for example
     dvc update -R reduction/raw).
   * Write your own code from the method. Any general library is fine; say which you used.
   You may still see some of the explainer's numbers in what you are allowed to read. Never adjust
   anything to move towards them.
7. Before comparing anything, write down what you will count as a match. For example: differences small
   compared with the error bars, since the data are the same; the same bins flagged as reliable. Then commit
   your code, your outputs and this criterion. The commit records that phase 1 came first.
8. Phase 2, compare. Now you may read everything, including the explainer's code and outputs, and run its
   pipeline. Compare value by value, and judge against the criterion you committed.
   * Where you differ, find out why if you can, and say whether the cause is in your code, in the
     explainer's code, or in the written record (unclear, incomplete, or not what the code does).
   * If you change your own code after the first comparison, commit the new version, report both
     versions, and base the outcome on the first.
   * Do not edit the explainer's files. If you think they contain a mistake, show its effect with a
     changed copy in your own folder, clearly labelled.

COMPARED
9. A comparison with the publication follows the written plan that the task names. Either re-run the
   comparison's DVC stage and compare its outputs with the committed ones, or write your own comparison
   code from the plan before reading the explainer's comparison code, and see whether it gives the same
   numbers and the same outcome. The task says which. If you also re-derive the result in this session,
   finish phase 1 of the re-derivation first.

REPORT
10. Write verification/<date>-<you>/REPORT.md in the format that verification/README.md gives. Also include:
    * the reading log;
    * every assumption you made;
    * every place where the written record was unclear or wrong, or did not match the code;
    * the start and end times, any messages from humans during the work, and tokens or cost if your tool
      shows them;
    * this prompt, word for word.
    Put your code, small outputs (under 1 MB each) and logs in the same folder. Never commit raw data or
    FITS files.
11. Commit on your branch. Do not push, open issues or open pull requests. Stop and show the report.
```
