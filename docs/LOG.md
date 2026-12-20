# Work log — pilot (1H 0707–495 lags)

Chronological and append-only. Failed attempts stay here.

## 2026-11-19 — session 1 (explainer: Claude Opus 5.5, Claude Code)
**Setup**
* Andy had created the venv in the repo root itself (`source bin/activate`; Python 3.15.2 Homebrew), not in
  `.venv` as CLAUDE.md said. We kept Andy's venv and updated CLAUDE.md.
  The venv-generated `.gitignore` (a single `*`) would have hidden every project file from git, so it was
  replaced with explicit ignores for `bin/ include/ lib/ share/ pyvenv.cfg`.
* Installed numpy, scipy, astropy, stingray, matplotlib, pyyaml (exact versions in `requirements.lock`).
  DVC 3.67.1 comes from Homebrew (has https and s3 support) and is not in the venv.
* `git init -b main`; `dvc init`; `core.autostage = true`; `core.analytics = false` (repo-level opt-out of
  DVC usage analytics). Default remote `localstore` → `~/dvc-remotes/retrace`, set in
  `.dvc/config.local` (not committed, because it is a machine-specific path).
* **Nothing committed yet** (Andy commits and pushes).

**Stage 1 — fetch.** Listed the HEASARC S3 PPS directories; file names and sizes match the spec.
Imported 10 files (5 event lists + 5 flare time series, ~916 MB) with `dvc import-url`.

**Literature for assumptions.** WebFetch of the arXiv PDFs returned undecodable binary. The saved PDFs were
converted with `pdftotext` and read (scratch copies only, not stored in the repo). Key finding: Z10 §5
describes how its Fig. 18 (which it says is similar to F09 Fig. 3) was made. It used background-subtracted
light curves, 4 × ~100 ks segments, 1.4 frequency binning, Nowak 1999 errors, and patterns "relaxed" for timing.

**Stage 2 — filter.** First run worked. The flare screen (0.4 c/s, chosen a priori) gives 328.6 ks against 330 ks
in F09 (comparison only). The screened GTIs are fragmented, which drove the timing segment choice (A-09).

**Stage 3 — lightcurves.** Ran first time.

**Stage 4 — lags.**
* Sign convention established empirically: Stingray's `time_lag()` is positive when its *first* light curve
  lags. numpy arg(conj(S)·H) is negative when hard lags. We use arg(conj(H)·S) (= K13's form), positive = hard lags.
* **Failed attempt:** the first self-test (red noise, tolerance 1 s) recovered 28.3 s for 30 s injected and the
  stage stopped. Diagnosed as red-noise leakage (white noise gives 29.8–30.2 s; red noise stays ~27.7 s even with 32
  segments). Changed the pass/fail test to white noise; the red-noise result is now a reported diagnostic (M-02).
* First complete run: the analytic errors were visibly invalid at the noise floor. **Post hoc**, a reliability
  flag was added (A-13: intrinsic coherence defined and K ≥ 30). This changed which bins enter the summary
  numbers: the low-frequency mean went from +88 ± 14 s (5 bins) to +81 ± 15 s (3 bins), and a spurious sign
  change at 2.2e-5 Hz dropped out. The high-frequency mean (−16.8 ± 3.4 s) did not change.
* Baseline result: positive lags at low frequency, sign change at 5.9e-4 Hz, most negative reliable bin −31.7 ± 8.1 s
  at 1.34e-3 Hz, weighted mean −16.8 ± 3.4 s over 7e-4–5e-3 Hz. Not yet compared bin by bin with Fig. 3.
* Concern noted after looking at the diagnostics: end-of-orbit flares fall inside the 0301 and 0401 windows.
  The baseline was **not** changed after seeing the lags; this becomes the top sensitivity test.

**Later in session 1 (housekeeping)**
* First commit `b60e201`, made at Andy's request (not pushed). Just before it, the DVC remote's absolute path in this
  log was rewritten as `~/dvc-remotes/retrace` (a machine-specific path in a soon-to-be-public repo).
* Licences added at Andy's request: MIT for software (`LICENSE`), CC BY 4.0 for everything else (`LICENSE-docs`; legal
  code downloaded from creativecommons.org and included unmodified). Copyright holder written as Andy Young, pending a
  check of the University of Bristol IP policy.
* Andy confirmed the copyright holder (Andy Young) and that his work email may appear in the public commit history.
* Andy pushed the repository to GitHub (public: github.com/phajy/Retrace). The DVC cache stays local for the
  pilot; verifiers re-download the raw data from HEASARC.

**Later in session 1 (documentation pass)**
* New `figures` DVC stage copies the flare-screen and light-curve plots from DVC-tracked `output/` folders
  into git-tracked `results/figures/`, so GitHub pages can show them. `dvc repro` ran only this stage
  (upstream stages unchanged).
* Added `docs/METHODOLOGY.md` (roles, chain of trust, levels of checking, check-request lifecycle, labels,
  independence limits, proof-of-concept simplifications), `results/R1-lag-frequency.md`, a restructured
  score sheet with result IDs and separate re-run / re-derived / compared columns, `verification/README.md`,
  GitHub issue forms (check request, question, verification report), a pull-request checklist and
  `.github/labels.sh`. README rewritten as a front page. No analysis code or results changed.
* Created the eight issue labels on GitHub with `.github/labels.sh` (at Andy's request). GitHub's default
  `question` label already existed and was updated in place. Its colour was set back to GitHub's original
  purple so it differs from `documentation`.
* Andy confirmed he is the "Young" among the F09 authors. Disclosed in the README and in `METHODOLOGY.md`
  (conflict of interest). His recollections of the original analysis would be a separate, labelled source
  (`AY` in `assumptions.md`). None has been used.
* GitHub did not recognise `LICENSE-docs` as CC BY 4.0 because of the scope header at its top (the sidebar said
  "MIT, License"). `LICENSE-docs` is now exactly the official legal code. The copyright line and the licence URL
  moved to the README's Licence section, which already said which licence covers which files.

**Later in session 1 (column-hash gap, found while planning the first verification)**
* The README told verifiers to compare FITS products by column content using
  `reduction/filter/output/content_hashes.json`. That file was inside a DVC-tracked folder, so a fresh clone
  (no DVC remote) had no reference to compare against. The light-curve FITS files had no column hashes at all.
* Fix: new `tools/fits_hashes.py` hashes every column of every binary table *as read back from the written
  file*. The filter and lightcurves stages now write git-tracked `content_hashes.json` files with it.
  Before switching, the read-back hashes were checked against the old in-memory ones: all 130 identical.
  They now also cover the `FLARELC` tables (150 hashes in total).
* `dvc repro` re-ran filter, lightcurves and figures. Every FITS file, plot, summary and lag output is
  byte-identical to before. The lags stage was skipped because its input did not change. The only difference
  in `reduction/filter/output` is that `content_hashes.json` moved out of it.

**Later in session 1: check request #1 (background flares; opened by Andy as a human challenger)**
* The request asked to "re-run leaving in the flares", with criterion "not significantly changed". Before running,
  the explainer wrote down an operational reading in `results/checks/issue-1/PLAN.md`: background subtraction off,
  with explicit 1σ thresholds. Andy approved it, and it was posted to the issue at 22:13 UTC, before the run.
* Ran `dvc exp run --temp -n issue-1-no-bkg-subtraction -S lags.background_subtract=false` on `9eea9a1`. Note for
  future checks: `-S` rewrites the layout of `params.yaml` in the experiment commit. A parsed comparison confirmed
  only that one value changed.
* `results/checks/issue-1/compare.py` applied the criteria mechanically. No criterion was triggered: the largest
  change in a reliable bin was 0.34σ, and the means moved by +0.28σ and −0.07σ. Two unreliable bins moved more,
  including the 39 mHz noise-floor bin that flips sign. That is consistent with the A-13 flag.
* Outcome `confirmed`. The baseline is unchanged, as the plan specified. Updated A-08, the R1 page, the lag stage's
  EXPLAIN, the score sheet and METHODOLOGY (agent posts appear under Andy's GitHub account).

**Session 1 continued, 2026-11-20 (UTC): first independent verification (re-run of R1 and R3)**
* Andy ran Grok 4.7 High Fast in Cursor as a verifier in a new empty folder (`~/GitHub/Retrace-check`), with a
  prompt drafted by the explainer. It cloned `9eea9a1` (check request #1 was not yet pushed), followed the README,
  and committed its report on a local branch without pushing, as instructed. Report:
  `verification/2026-11-19-grok-4.7-high-fast/REPORT.md`. Outcome: matches. All three computing stages re-ran,
  `dvc.lock` was unchanged, and every compared output was identical.
* Checked on receipt by the explainer, against the repository: every checksum the report quotes (16 files,
  3 directories, 10 raw downloads with sizes) matches `dvc.lock` and the `.dvc` files at `9eea9a1`. The logs show
  the stages running and both self-tests passing. `9eea9a1` and current `main` have the same pipeline, lockfile,
  parameters, package versions and code.
* Andy pushed the branch. With his go-ahead the explainer opened issue #2 (Verification report) and PR #3, then
  merged PR #3 with a merge commit (`ba8aecc`), so the verifier's commit `0b9284e` is unchanged in the history.
* Found by the verifier: `analysis/lags/lag_frequency.csv` mixes `\n` (comment lines) and `\r\n` (CSV rows).
  Cosmetic. Recorded under "Mistakes caught" and in the lags EXPLAIN; the fix waits for the next lags change.
  Also reported, not repo problems: a `numba` warning from Stingray, an extra pip upgrade, and Cursor's sandbox
  blocking `git clone` and `dvc` until they were re-run outside it.
* Recorded in METHODOLOGY: verifier commits made in Cursor carry Andy's git identity, so the report says who
  verified. The verifier's prompt was drafted by the explainer and is quoted in the report.
* Updated the score sheet (R1 and R3 re-run: matched at `9eea9a1`; a Verifications row), the R1 page, the README
  (status, reproduce section, who did what) and `verification/README.md`.

**Session 1 continued, 2026-11-20 (UTC): question #4 (raw vs intrinsic coherence; asked by Andy as a human)**
* The question showed a documentation gap. The README did not explain the coherence panel of the R1 figure,
  and the lags EXPLAIN gave only formulas. Both now explain it in plain language.
* New `results/answers/issue-4/coherence_noise.py` (output `coherence_noise.json`) gives the numbers behind the answer:
  power-to-noise ratios per bin, and the intrinsic coherence recomputed with the noise levels scaled by ±5% using the
  same Stingray function. At the nominal noise level it reproduces the stored values (asserted in the script).
* Finding (fact): where the power is only 1.2–3 times the noise (1.3–3.7 mHz), the intrinsic coherence is very
  sensitive to the noise level (0.40–0.83 at 3.7 mHz for ±5%). Above 1e-2 Hz the measured power over the predicted
  noise averages 0.98 (soft) and 1.00 (hard), so the noise level is right to about 2%. No result or flag changed.
* METHODOLOGY: calculations behind answers go in `results/answers/issue-<N>/`.

**Session 1 continued, 2026-11-20 (UTC): plan for the comparison with F09 Fig. 3**
* Andy decided to compare with the paper before any re-derivation, and that Fig. 3 is digitised twice,
  independently: by himself with WebPlotDigitizer (not blind: he has seen our result) and by an AI agent in Cursor
  (blind: told not to open our results).
* Wrote `results/compare/PLAN.md` (what is compared, statistics and outcomes, fixed before any point is digitised)
  and `results/compare/DIGITISE.md` (rules, file format and the AI digitiser's prompt). The main statistic is the
  difference in units of F09's own error bar, because both analyses use the same photons. New assumptions A-15
  (comparison bins from the frequencies of F09's points), A-16 (F09 error bars are ±1σ), A-17 (arXiv version of
  the figure) and A-18 (digitisation uncertainty).
* Next, in this order: commit the plan; write and test the `compare` code on made-up input and commit it before any
  digitised values are in the repository; then the two digitisations.

**Session 1 continued, 2026-11-20 (UTC): comparison code, written before any digitised values exist**
* `results/compare/compare.py` implements PLAN.md (`13438ec`). Our values on F09's bins come from `lags.bin_spectra`,
  the function that made R1, applied bin by bin. A self-check on every run re-bins on the lags stage's own bins and
  must reproduce `lag_frequency.csv`. Choices the plan left to the code are listed in `results/compare/EXPLAIN.md`.
* `results/compare/test_compare.py` tests it on made-up input: our own lags on 1.6× bins with made-up reading errors,
  never F09 values. All 30 checks passed. Two tests failed on the first run and were fixed in the tests, not the
  code: the δ check had ignored the 0.5% floor, and the edge-shift variants were wrongly expected to "agree".
* Finding: comparing our spectrum with itself after shifting the bin edges by ±0.05, ±0.10 and ±0.25 of a bin gives
  largest |z_F| of 0.51–0.55, 0.66–0.81 and 1.45–1.68. Binning alone can therefore turn "agrees" into "agrees, with
  differences" unless F09's bins are recovered to about a tenth of a bin. The criteria in PLAN.md are unchanged;
  whether to change them before digitising is Andy's decision.
* The `compare` stage is in `dvc.yaml` but commented out until both digitisations are committed; `dvc status` is unchanged.

**Session 1 continued, 2026-11-20 (UTC): Amendment 1 to the comparison plan, before any digitising**
* Andy asked to discuss changing the criteria after the binning finding, before digitising starts. To make the
  discussion concrete, the explainer first measured, in a scratch script outside the repository, how far choices
  that F09 does not state, or that Fig. 3 cannot show, move our own spectrum on our own 1.4× bins. Only our own
  data were used. The scratch script was then replaced by the `compare_calibration` stage, which gives the same
  picture (`results/compare/calibration.json`).
* Finding (fact):
  * Over our 9 reliable bins, the reference variants (edges moved by ±0.05 and ±0.10 of a bin; 95, 90 or 80 ks
    windows; the window at the end of the stretch) move single bins by rms 0.26–0.57 and at most 1.05 of their error.
  * A quarter-bin edge shift moves one bin by 2.81 of its error. Cutting the windows into 4 segments moves one by 1.74.
  * The high-frequency weighted mean moves by at most 0.53 of its error, and the sign change stays within
    5.6–6.4×10⁻⁴ Hz.
  * Under the original rule, a faithful reproduction would therefore probably not "agree", and a quarter-bin
    error in the edges alone could make it "not agree".
* Andy chose to amend the plan as the explainer proposed (Amendment 1):
  * Agreement is decided on the high-frequency weighted mean (new statistic z_mean; thresholds 1 and 2) and on the
    sign change, together with the opposite-sign criterion as before.
  * The points are judged bin by bin against our own spread (A-19), recomputed on F09's bins. Points outside it
    give "agrees, with differences".
  * The outcome under the original rule (13438ec) is still computed and reported.
  * The reference variants were chosen by a rule (choices the paper and the figure leave open, close to Z10's
    description), with no F09 value and no AY recollection. A weighted mean below 5×10⁻⁴ Hz was considered as a
    further criterion and rejected: it moved by up to 3σ in the scratch measurement, because bins drop in and out
    of the reliable set where the lag changes steeply.
* Code: `compare.py` gained a second self-check (rebuilding the baseline segments from the light curves must give
  the lags stage's cross spectrum exactly), the reference variants, z_mean, the amended rule (the original rule kept
  as `classify_original`) and a `--calibrate` mode. `lags.py` is unchanged.
* Tests reworked: 58 checks, all passed on the first run, and repeat runs give identical files. Before that run, one
  rule was changed: a missing own spread now gives "not covered by the plan" instead of "agrees, with differences".
* New active DVC stage `compare_calibration` (no F09 value). The `compare` stage stays commented out until both
  digitisations are committed. Updated PLAN.md, EXPLAIN.md, A-19 and the README stage row.
* PLAN.md is the one repository file, besides DIGITISE.md, that the blind AI digitiser may read. Its Amendment 1
  section therefore gives the spread as rms and |z| values and relative shifts only, not our lags or our sign-change
  frequency. A first draft quoted the sign-change frequency range and was corrected before anything was committed.

**Session 1 continued, 2026-11-20 (UTC): the two digitisations received; the record corrected**
* Andy had already done both digitisations and pushed them to `digitise/ay` (`95d1a75`) and
  `digitise/ai-grok-4.7-2026-11-20` (`7f0853a`). Both branch from `13438ec` and change only their own folders.
* Timing (git commit times):
  * plan `13438ec` at 09:58;
  * AI digitisation at 10:10;
  * AY digitisation at 10:54;
  * compare code and Amendment 1 (`6426985`) at 13:45.

  So the code and Amendment 1 came after the digitisations, not before, as PLAN.md's order of work required.
* **The explainer had not seen any digitised value:** the branches first reached the explainer's checkout at 14:12,
  through a pull recorded in the git reflog.
* **Andy approved Amendment 1 after making his digitisation,** having seen our result. Whether he had compared his
  points with R1 by then is not recorded.
* **Correction of earlier entries.** The two log entries above headed "comparison code, written before any digitised
  values exist" and "Amendment 1 ... before any digitising" are wrong about the timing. So is the commit message of
  `6426985`, which said Amendment 1 was made before any point was digitised. The entries are left as they were.
  PLAN.md (new section "What actually happened"), EXPLAIN.md, A-19, the README, the R1 page, `compare.py` and the
  `dvc.yaml` comments are corrected. Andy agreed that the record should say this plainly.
* **The AI digitiser departed from the instructions in three ways,** all stated in its own notes:
  * it was not blind: it worked in the Cursor workspace of the 2026-11-19 verification, where it had read the R1 page
    and our lag table;
  * it did not start from a clean clone;
  * its prompt was one line asking it to follow DIGITISE.md, not the drafted prompt.

  Its reading came from the PDF's drawing commands, with a committed script (`extract_fig3.py`) that can be re-run on
  the PDF (SHA-256 recorded). Andy decided that the digitisation need not be repeated.
* **Step 4 of PLAN.md (agreement check),** run with the committed `compare.py` functions, without computing anything
  from our spectrum:
  * 12 points in each digitisation, one series, horizontal bars on every point;
  * all 12 matched, none failing;
  * largest differences 0.35 s in lag (0.05 of F09's error bar), 0.003 dex in frequency, and 0.006 dex for the bar ends;
  * δ is the 1.25 s floor for every point.
* **Found on receipt** (details in `results/compare/EXPLAIN.md`):
  * point 2's upper error bar ends on the top of the plot frame (200 s); its bin has K = 20 and can never count;
  * averaging the bar ends leaves small gaps that drop 11 of our Fourier frequencies;
  * the low-frequency bin edges sit on multiples of about 2.49×10⁻⁵ Hz. That suggests F09 used segments of about
    40 ks, not the 100 ks of A-09; it is a candidate for a sensitivity test after the comparison.
* AY's notes do not give the WebPlotDigitizer version or the resolution of the screen grab, and his frequency axis was
  calibrated on the unlabelled 2×10⁻⁵ tick. Given the agreement with the vector reading, this is not followed up.

**Session 1 continued, 2026-11-20 (UTC): Amendment 2, F09's values from the vector reading**
* Andy decided that F09's values should come from the AI's vector reading of the PDF (`ai-grok-4.7-2026-11-20`),
  not from the mean of the two readings. His reason: reading the PDF's drawing commands is more precise than his
  points placed by eye on a screen grab, and the two readings agree (largest differences 0.35 s and 0.003 dex).
* The decision was made after both digitisations were received and had passed the agreement check, and before the
  comparison was run. The explainer had not computed our values on F09's bins.
* This departs from PLAN.md step 4 ("neither reading is ever preferred"), so it is Amendment 2 (new assumption
  A-20).
  * δ still comes from both readings (A-18).
  * Only points found by both are compared.
  * The mean of both readings, and each digitisation on its own, are reported as sensitivity variants.
  * With the bins from the vector reading, the small gaps left by averaging the bar ends no longer arise, except in
    the mean-of-both variant.
* Code: `compare.py` gained `primary_points` and `PRIMARY_DIGITISATION` (overridable with `--primary`; `none` gives
  the mean of both). It writes `digitised_primary.csv` beside `digitised_combined.csv`.
* Tests: the new tests passed on their first run (67 checks). Two new checks were then changed: one that tested
  nothing (it only checked that the demonstration folder existed) was removed, and the δ check was strengthened
  so that it can tell "δ from both readings" from "floor only". That leaves 66 checks, all passing; repeat runs give
  identical files.
* Andy decided that Grok's extraction does not need to be re-run on the PDF.
* Not yet done: merging the two digitise branches into `main`, uncommenting the `compare` stage, running it.

**Session 1 continued, 2026-11-20 (UTC): the comparison with F09 Fig. 3 run**
* Merged `digitise/ai-grok-4.7-2026-11-20` (`7f0853a`) and `digitise/ay` (`95d1a75`) into `main` with merge commits
  (`0bed961`, `b770923`), so that the digitisation commits keep their original times. Uncommented the `compare`
  stage as written and ran it with `dvc repro compare`. All 66 tests passed and both self-checks passed.
* **Outcome (PLAN.md with Amendments 1 and 2): agrees, with differences.**
  * The high-frequency weighted mean (0.7–5 mHz): ours −17.5 ± 3.4 s, F09 −19.0 ± 3.5 s, z_mean +0.39.
  * The sign change falls between the same pair of bins: ours at 6.4×10⁻⁴ Hz, F09 at 6.1×10⁻⁴ Hz.
  * No bin has opposite signs.
  * Of the 8 bins that count, bins 3 and 9 are outside our own spread: z_F +1.88 and +1.78, against a limit of
    0.94; rms z_F 0.98, against 0.44.
  * The original rule gives the same outcome, for the same bins. So do the mean of both digitisations and each
    digitisation on its own.
  * The error bars are similar (median ρ 0.97).
* Side results:
  * The ratio between F09's point frequencies falls from 2.0 to 1.44, so it is not constant and A-11 is not
    updated.
  * F09's own points average −19.0 ± 3.5 s over 0.7–5 mHz, and the most negative is −27.1 ± 6.3 s.
* **Changed after the run, presentation only.** In the figure, the title was cut off, our unreliable value in bin 2
  (264 s) was off the top because the y-range covered only the bins that count, and the footer named only
  Amendment 1. Fixed in `compare.py` and re-run. `comparison.json` and `comparison.csv` are the same run's numbers
  (the stage re-ran with identical results), and the calibration output is unchanged.
* **Writing the result page,** three values copied from printouts that were already rounded to two decimals came
  out 0.1 off in the last digit. A script check of the page against `comparison.json` caught them before
  committing.
* New: `results/compare/RESULT.md`. Updated: R1 page (Compared row, known concerns 4 and 5), score sheet (Compared
  column, a row in Verifications, two mistakes caught), README (status, stage row), EXPLAIN.md (status).
* Possible next steps, not started: sensitivity tests for the two bins outside our spread (A-07 PATTERN ≤ 12;
  segments of about 40 ks, as F09's frequency grid suggests), reported next to this result and never replacing it.
  A re-derivation of R1 by a verifier is still needed before any reproduction claim.

**Session 1 continued, 2026-11-20 (UTC): who ran a check, and lessons from the comparison**
* Andy asked whether the comparison should count as a verification step. The explainer agreed that it should not.
  The explainer computed R1, wrote the comparison plan and code, proposed both amendments and ran it; the only
  independent inputs were the digitisations.
* The score sheet had listed the comparison in its "Verifications" table. Its row was also cut off from the table by a
  blank line, so GitHub did not show it as part of the table. Both are fixed. The table is now "Checks run", with
  columns for who ran each check and whether they were independent of the explainer. The re-run of 2026-11-19 is
  marked independent, and the comparison is marked not independent. The R1 page, the result page and the README say
  the same. Both mistakes are recorded under "Mistakes caught".
* Lessons written into `docs/METHODOLOGY.md` (new section "Comparing with a publication", plus additions to "Levels of
  checking" and "Independence and its limits"):
  * judge differences against our own spread of reasonable choices, and say what that spread covers;
  * lead with the numbers, not the category;
  * freeze the plan and the code before the data exist, and make the order checkable. A git tag that the
    comparison stage enforces is proposed, not implemented;
  * once the data exist, amendments are secondary to the first registered rule;
  * blind checkers start in a new clone and a new workspace;
  * read figures twice, by script where possible;
  * check hand-copied numbers by script.
* The same rules were added in short to `CLAUDE.md` (checking workflow), `verification/README.md` (new session; say
  whether you had seen results before) and `results/compare/DIGITISE.md` (new workspace for the AI digitiser).
* Not done: the tag check in the comparison stage, and a stage that checks result pages against their outputs.

**Session 1 continued, 2026-11-20 (UTC): one prompt for every verifier**
* Andy asked what to do next for the proof of concept. The explainer suggested, in order:
  1. an independent re-derivation of R1, and an independent comparison;
  2. a planted-mistake test;
  3. automated checks of result pages;
  4. a summary page for reviewers.
* So that the explainer does not write instructions for a particular check, there is now one generic prompt,
  `verification/PROMPT.md`, for every result and every check type. Only the commit, the tasks and the verifier's model
  are filled in. It says nothing about any result or known concern, or about whether the commit contains mistakes,
  so planted-mistake tests can use it too.
* A re-derivation has two phases. In phase 1 the verifier reads only the method (named README sections, the
  specification, `docs/assumptions.md`, `params.yaml`, `dvc.yaml`, and each `EXPLAIN.md` without its "Results" and
  "Comparison" sections). It does not open the explainer's code for those stages, their outputs, `docs/LOG.md`,
  `results/` or other reports, and it does not run `dvc repro`. Before comparing, it commits its code, its outputs
  and its match criterion. In phase 2 it may read everything; the outcome rests on the first version.
* The method documents still quote some of our numbers (for example the coherence section of the lags `EXPLAIN.md`
  and the README status box), so phase 1 is not fully blind. The prompt says so and forbids adjusting towards them.
* The verifier must not ask the maintainer about the method, because the maintainer (an F09 co-author) may know
  things that are not in the record. Where the record leaves a choice open, the verifier makes and records its own.
* Andy reviewed the prompt the same day without changing its text, and decided to try the phase 1 reading rules
  as written. The verifier sets its own match criterion, and the rule against method questions stands. Linked from
  `verification/README.md`, `docs/METHODOLOGY.md` ("Independence and its limits") and `CLAUDE.md`.
* While checking the paths the prompt names, the explainer found that the lags `EXPLAIN.md` still called the
  comparison stage "not yet built". Its heading now says the section was written before the formal comparison, and
  it links to the result; the section's text is unchanged.

**Session 1 continued, 2026-11-21 (UTC): the first re-derivation, by an independent verifier**
* On 2026-11-20 Andy ran a verifier, Grok 4.7 High Fast in Cursor, with the generic prompt at `9cb723d`. Its tasks: R1
  and R3 re-derived from the raw archive files, and R1 compared with F09 using its own code written from `PLAN.md`.
* Andy pushed its branch. The explainer checked the branch before merging:
  * it only adds files in `verification/2026-11-20-grok-4.7/`;
  * no file is over 1 MB, and there are no raw data or FITS files;
  * the phase 2 commit changes no phase 1 file.

  The explainer opened [PR #5](https://github.com/phajy/Retrace/pull/5) on Andy's go-ahead and merged it with a merge
  commit (`ec145ed`).
* The verifier's outcomes:
  * R3 re-derived: **matches** (difference 0 s).
  * R1 re-derived: **differs** under its own criterion, committed before comparing. The same 9 bins are reliable. The
    bins at 2.61 and 3.655 mHz and the 0.7–5 mHz mean differ by 0.114, 0.162 and 0.104 of 1σ; the limit was 0.10.
  * R1 compared with F09, own code: **matches** our comparison, with the same outcome and the same two bins.
* The verifier traces the R1 difference to the written record: neither the lags `EXPLAIN.md` nor A-10 says that every
  partly exposed 10 s bin (`FRACEXP < 1`) is treated as a gap and interpolated. The explainer confirmed this in
  `lags.py`, together with two smaller gaps the verifier found:
  * the Poisson level is described as a sum of per-bin variances, but the code scales the mean variance of the fully
    exposed bins;
  * the first frequency edge and the kept last bin are not stated.

  All three are recorded under "Mistakes caught" as not yet fixed.
* Limits of this check, recorded with it:
  * It was not fully blind: a repo-wide search showed the verifier some of our numbers before phase 1. Its report
    says so.
  * Both of its commits have author and committer times exactly on the minute, while the explainer's commits record
    seconds. So the order of its phases rests on its reading log, not on the commit times.
  * `dvc repro` was blocked in its session, so its comparison rebuilt the input spectrum (within 0.007 s of ours).
  * All the independent AI checks so far, both verifications and the primary digitisation, are by one model family
    (Grok 4.7 in Cursor).
* The explainer did not judge the outcome. The numbers copied into the score sheet, the R1 page, the comparison result,
  the README and `verification/README.md` were checked by script against the verifier's output files and ours.
* Next: state the three rules in the lags `EXPLAIN.md` and A-10. This documents what the code already does and changes
  no number.
* The explainer posted the *Verification report* issue on Andy's go-ahead
  ([#6](https://github.com/phajy/Retrace/issues/6), labels `verification` and `outcome: mistake found`) and linked it from
  the pages above.

**Session 1 continued, 2026-11-21 (UTC): the three gaps in the written record, fixed**
* Following the verifier's report ([#6](https://github.com/phajy/Retrace/issues/6)), the lags `EXPLAIN.md` and A-10 now
  state the three rules the record had left out. Each was read from `lags.py`, and the numbers quoted were measured
  from our own light curves and outputs. No code, parameter or output changed, and `dvc status` is clean.
  1. **Gaps:** every 10 s bin not entirely inside the CCD-4 standard GTIs (`FRACEXP` < 1) is a gap, partly exposed
     bins included, and is filled by linear interpolation. Runs of gap bins are allowed up to 200 s. In the baseline,
     the gap bins per window are 5, 5, 2 and 3 partly exposed plus 6, 1, 0 and 0 with no exposure. That gives the
     11, 6, 2 and 3 the file already quoted.
  2. **Poisson level:** per window, the mean variance of the fully exposed bins times the number of bins, then
     averaged over the windows. Measured against the plain sum of the recorded variances, it is 3.6×10⁻⁴ (soft) and
     3.8×10⁻⁴ (hard) higher; the verifier had estimated about 10⁻³. The code comment that says "sum of the per-bin
     variances" is left until the next real change to the lags stage, with the line-ending fix. Changing `lags.py`
     now would change `dvc.lock`, and the code the verifier checked would no longer be the current code.
  3. **Frequency bins:** the first edge is 10⁻⁵ × (1 − 10⁻⁹) Hz, a frequency on an edge goes to the upper bin, one empty
     bin is skipped, and the last, incomplete bin (0.0450–0.0630 Hz) is kept.
* The three "Mistakes caught" rows now say how each was fixed. The R1 page (concern 6), the score sheet and the README
  say the record now states the gap rule. The verifier's outcome for `9cb723d` is unchanged: R1 differs under its
  criterion. Whether the clarified record is enough could be tested by a new re-derivation from a later commit.

**Session 1 continued, 2026-11-21 (UTC): a second re-derivation of R1 and R3, by GPT-5.6 Sol High in Cursor**
* Andy ran the verifier with the generic prompt, filled in with commit `d104bc4` and the task "R1 and R3: re-derived,
  starting from the raw archive files." The explainer suggested a model family other than Grok (the earlier verifiers)
  and Claude (the explainer); Andy chose GPT-5.6.
* Checks on receipt, before merging:
  * the branch starts from `d104bc4` and adds 15 files, all in its own folder, none over 1 MB, no raw data or FITS files;
  * three commits, timed to the second: `fb4d748` (phase 1), `5d28d40` (phase 2) and `c1c99d7` (report);
  * no phase 1 file changes after `fb4d748`; the command log and the reading log only grow.

  Merged in [#7](https://github.com/phajy/Retrace/pull/7) with a merge commit (`9cd9978`).
* **Outcome, as the verifier reports it.**
  * **R1 re-derived: matches** its own criterion. The same 25 bins and the same 9 reliable bins. The largest
    reliable-bin difference is 0.057 s (0.0037 of 1σ), and the 0.7–5 mHz mean is −16.797 ± 3.355 s against our
    −16.789 ± 3.355 s. The gap rule stated in the record at `d104bc4`
    ([#6](https://github.com/phajy/Retrace/issues/6)) was enough for this verifier.
  * **R3 re-derived: could not complete.** Phase 1 may not read the score sheet, the only place R3 was defined, so no
    R3 value was committed before comparing. A labelled post-comparison extraction gives 328 593.80 s, the same as
    ours, and the verifier does not count it.
* **A second process wrote into the verifier's folder.** At about 12:15 UTC it appended a second program to the
  verifier's `derive.py` and made its own commit (`43e6802`, not pushed). The verifier moved to a separate worktree at
  `d104bc4` and repeated phase 1 there.
  * Andy started one agent. Whether the second process was a sub-agent of it is not known.
  * Found on receipt, and not stated in the report: the committed `PHASE1.md` also holds the second process's phase 1
    record, with a second criterion (0.05 of 1σ). The committed `READING_LOG.md` holds the second process's rows, which
    show our code being opened at 12:13:56, before the verifier's phase 1 commit at 12:19:44. Neither is labelled.
  * The committed `derive.py` uses Stingray with `adjust_bias=True`, as the verifier's own record says. The second
    record says its code does not use Stingray. The reported numbers are within the limits of both criteria.
  * Recorded as limits in the score sheet and the PR description. The verifier's files were not changed.
* **Gaps in the written record it found**, each confirmed by the explainer in the code (and, for the coherence, in
  Stingray 2.3.2's source), and fixed in the record. No code, parameter or output changed, and `dvc status` is clean.
  * Nothing a phase 1 re-derivation may read said what R1–R3 are. The spec now has a "Result IDs" table with F09's
    values only, and the filter `EXPLAIN.md` names R3 (the total of the flare-screened standard GTIs, `gti_total_ks`).
  * "Bias term from Ingram 2019" in the lags `EXPLAIN.md` did not say that the bias term is not iterated
    (`adjust_bias=False`). Iterating it changes a reliable bin's coherence by up to 0.005 (the verifier's check); no
    lag, error or flag moves.
  * Four filter and light-curve details: the upper energy limits of the centroid and flare selections, the events used
    for the sky↔RAW fit, the flare-rate denominator, and that the last partial 10 s bin is dropped.
  * The R1 page's concern 6 still said the gap rule was not in the record.
* The explainer did not judge the outcome. The numbers copied into the score sheet, the R1 page, the comparison result,
  the README and `verification/README.md` were checked by script against the verifier's output files and ours.
* The explainer posted the *Verification report* issue on Andy's go-ahead
  ([#8](https://github.com/phajy/Retrace/issues/8), labels `verification`, `outcome: confirmed` and `outcome: mistake found`)
  and linked it from the pages above.
* Proposed, not done: a line in the prompt telling a verifier to work alone and start no sub-agents. That changes the
  reviewed prompt text, so it needs the maintainer's review first. Still deferred to the next change to the lags stage:
  the `lags.py` Poisson comment and the CSV line endings.

**Session 1 continued, 2026-11-21 (UTC): what "reproduced" means, and sub-agents**
* The explainer closed [#8](https://github.com/phajy/Retrace/issues/8) on Andy's go-ahead, with a comment pointing to
  `901e8ed`.
* **"Reproduced".** Andy asked whether R1 could now be called reproduced, perhaps with a tolerance that allows small
  differences from F09, since minor choices such as binning can move points. Agreed, after discussion:
  * A result is *reproduced* when independent verifiers have re-run it and re-derived it, and both matched, each
    re-derivation under the criterion its verifier committed before comparing. Pages say it in those words and name
    the checks. Defined in `docs/METHODOLOGY.md` ("Levels of checking") and pointed to from the score sheet.
  * It says that the result follows from the data and the written method, independently of the explainer's code. It
    does not say that the method is right or that the result agrees with the paper. The comparison's outcome is always
    reported next to it.
  * The comparison with F09 keeps its registered outcome, "agrees, with differences". The explainer advised against a
    looser comparison tolerance now, for three reasons:
    * the data already exist, so a new tolerance would be an amendment, secondary to the registered rule;
    * our own binning and segmentation variants move points by at most 0.94 of F09's error bars, while bins 3 and 9
      differ by 1.88 and 1.78;
    * the maintainer is an F09 co-author.
  * Andy's point can be tested: segments of about 40 ks (A-09), PATTERN ≤ 12 (A-07) and the reduction (M-01) are not
    in our spread. If they move bins 3 and 9 that far, that would be reported as a secondary finding. A tolerance for
    future comparisons can be registered before their data exist.
  * R1 meets the definition: re-run at `9eea9a1` and re-derived at `d104bc4`, both matched, on outputs unchanged since
    `b60e201`. The README, the R1 page, the comparison result and the score sheet now say "R1 reproduced: re-run and
    independently re-derived from the raw data (both matched)", next to the comparison's outcome.
  * R3 also meets the definition, from earlier checks: re-run at `9eea9a1` and re-derived at `9cb723d`, both matched.
    It is not yet labelled reproduced on any page; that waits for the maintainer.
* **Sub-agents.** The prompt will not forbid them: they are a reasonable way to work, and later tasks may need them.
  The problem in the GPT-5.6 run was a second worker that shared the folder, opened our code while the verifier was
  still in phase 1, and left unlabelled text in the committed files. A sentence for the prompt is drafted: sub-agents
  are part of the verifier and follow the same rules. It waits for the maintainer's review, as the prompt requires.
  * Reviewed by the maintainer on 2026-11-21 and accepted without changes. Step 3 of `verification/PROMPT.md` now
    reads: "You may use sub-agents or parallel agents. They are part of you as the verifier and follow every rule in
    this prompt: each works in its own folder or worktree, none opens anything that step 6 forbids before your phase 1
    commit, and the reading log says which agent opened each file." The prompt's status note and the rules in
    `verification/README.md` say the same. Reports from verifiers started before this change quote the earlier
    prompt, which said nothing about sub-agents.

**Session 1 continued, 2026-11-21 (UTC): R3 labelled reproduced, with caveats**
* The maintainer decided to label R3 reproduced. It meets the definition agreed earlier today: re-run at `9eea9a1`
  and re-derived at `9cb723d`, both matched, by Grok 4.7 High Fast in Cursor in two separate sessions. The filter
  stage's `summary.json` has had the same checksum (md5 `adca30f2…`) since `b60e201`, so both checks saw the output
  that is committed now.
* R3 had no result page. `results/R3-net-exposure.md` is new: the check table, the label, the comparison (comparison
  only: F09's 330 ks against our 328.6 ks, with "net" undefined in F09), the facts and the provenance. The score sheet
  links it, and the README status block labels R3 with the same caveats.
* The caveats, taken from the verifier's report and the score sheet, not from new checks:
  * the re-derivation was not fully blind: before its phase 1 commit (`53c51d7`), a repository-wide search printed
    lines that included our net exposure, given then in the score sheet as 328.6 ks (rounded to 0.1 ks, the size of
    its 100 s tolerance). It reports that it opened none of those files in phase 1 and changed no code afterwards;
  * the order of its two phases rests on its reading log, because its commit times are rounded to the minute;
  * it chose the definition of R3 itself, because nothing phase 1 may read defined it at that commit. Its definition
    is the same quantity as the one added to the spec in `901e8ed`.
* The later re-derivation at `d104bc4` could not complete R3 (see above). A re-derivation from `901e8ed` or later
  would be the first that can read R3's definition before comparing.

**Session 1 continued, 2026-11-25 (UTC): a status page built from tracers**
* The maintainer asked for a more attractive overview of how far each result has been checked, with a traffic-light
  system and links to the evidence. Agreed design: a *tracer* is the record of one check, with links back to its
  evidence. Trust is not counted, because two re-runs are not worth one re-derivation. Two lights per result, not one:
  how far it has been checked, and how it compares with the paper. The lights are computed by fixed rules, never set by
  hand, and say how far a result has been checked, not whether it is right.
* New: `results/status.yaml` (the results and six tracers, taken from the score sheet and the reports; no new
  check was run), `tools/status_page.py`, the `status` DVC stage, `results/STATUS.md` and `docs/index.html` (both
  generated), and `docs/.nojekyll` so that GitHub Pages can serve `docs/` as it is. The rules are in
  `docs/METHODOLOGY.md`, "Status page and tracers". The README, the score sheet and `CLAUDE.md` point to them.
* Each tracer records the md5 of the outputs it checked, copied from `dvc.lock` at its commit.
  `tools/status_page.py --verify-history` checks all 17 recorded checksums against git history, and checks that the
  plain md5 of today's 4 outputs equals the md5 in `dvc.lock`: 21 PASS, 0 FAIL. A tracer goes stale when an output
  it checked changes, judged per result. The script refuses to run if an output it reads is not a dependency of the
  stage.
* The rules were tested on altered copies of the record: a stale R3 re-derivation drops R3 to "re-run matched"
  and leaves R1 unchanged; an R1 re-derivation that differs, as the latest one, turns R1 red; all R1 tracers stale
  drops R1 to "computed"; a missing checksum or an unknown outcome word stops the script.
* What the page shows now: R1 reproduced, with caveats, and agrees with the paper with differences (independently
  checked); R3 reproduced, with caveats, and comparison only; R2 not started. R1 gets "with caveats" from the
  rules, because both of its deciding checks recorded limits (the re-run's prompt was drafted by the explainer; the
  GPT-5.6 re-derivation had the second process and was not fully blind). The README headline does not say this.
* Still duplicated: the score sheet and `status.yaml` record the same checks. Until the score sheet's tables are
  generated from `status.yaml`, both are updated in the same commit. The maintainer switched on GitHub Pages
  (deploy from branch `main`, folder `/docs`) for the web version.
* Correction: the session's summary at the end of the build said "seven tracers". There are six; the R3 attempt that
  could not complete is part of the GPT-5.6 re-derivation's tracer, not a tracer of its own.

**Session 1 continued, 2026-11-25 (UTC): the score sheet generated from `status.yaml`**
* The status page went up (`1c7bdf9`), and the maintainer switched on GitHub Pages. To remove the duplication
  between the score sheet and the tracers, the maintainer agreed that the score sheet should be generated from
  `results/status.yaml`. The `status` stage now writes `results/SCORESHEET.md` as well.
* Moved into `status.yaml`: each check's "Independent of the explainer?" prose (`independence`) and "Outcome" prose
  (`outcome_detail`), the fuller "Run by" names, the check details ("from the raw archive files"), the comparison's
  note "inputs at `b770923`" (`commit_note`), and the "Mistakes caught" and "Planted-mistake tests" tables
  (`mistakes`, `planted`). The cells were extracted by script from the hand-written sheet at `1c7bdf9` and loaded back
  from the YAML to check that they are unchanged (all equal).
* Checked against the hand-written sheet: the 15 "Mistakes caught" rows and the planted-test table are identical, and
  every "Checks run" cell appears verbatim except one, by intent. The Grok comparison's "**yes**, as above" became
  "the same verifier and run as the re-derivation at `9cb723d`", because "above" depends on row order.
* What changed in content: the "Checks run" table gains a row for the challenge in #1, which was only in the
  "Challenges" column before (its prose written from `results/checks/issue-1/RESULT.md`); the explainer's comparison
  row shows its commit, `b5d8b4b`, next to "inputs at `b770923`". The "Results" table cells are now built from each
  tracer's outcome, criterion, note and caveats, with the check that sets the light first. Two notes were extended so
  that nothing in the old cells is lost (the explainer's comparison: summary numbers agree, 2 of 8 bins outside our
  spread; GPT-5.6 on R3: its post-comparison value, which it does not count). R3's "ours" text now names the
  0.4 counts/s threshold set in advance. R1's and R2's published values say "Fig. 3, …" and "Supplementary
  Information, …" instead of using a colon, to read cleanly after "F09:". The status page shows these changes too,
  and the fuller "Run by" names. No light changed.
* The script refuses to run if a tracer lacks `independence` or `outcome_detail`, if its `outcome_detail` does not
  name each of its outcomes, or if a `mistakes` or `planted` entry lacks a field. Each was tested on an altered copy.
  Output is the same on a second run; all 56 relative links in the score sheet and status page resolve;
  `--verify-history` 0 failures; `dvc status` clean.
* The status stage needs the venv's `python` on the PATH: run with `source bin/activate` first (a run without it
  failed with "command not found", after DVC had removed the old outputs; the second run restored them).
* Not changed: the result pages keep their hand-written check tables, and the comparison plan
  (`results/compare/PLAN.md`), which is frozen, still says "the score sheet".

**Session 1 continued, 2026-11-25 (UTC): the result pages' check tables generated**
* The maintainer agreed to generate the check tables on the R1 and R3 pages from `status.yaml` too. Each page now has
  one block between status markers, rewritten by the `status` stage: the two lights (the same as on the status page),
  and the check table, built like the score sheet's "Results" cells with each tracer's summary added. The rest of each
  page is still written by hand.
* The two pages are outputs of the `status` stage with `cache: false` and `persist: true`, so DVC never deletes them
  before a run (the script refuses to run without those settings, and if a page lacks exactly one block). Tested:
  a hand edit to a page's prose shows in `dvc status` as a modified output, and `dvc repro status` keeps the edit and
  restores the block; a hand edit inside the block is overwritten. So editing a page's prose needs `dvc repro status`
  before committing.
* The bold labels "R1 reproduced: …" and "R3 reproduced: …" set a level by hand, so they were removed; the generated
  lights now say it, by rule. The rest of those paragraphs (what "reproduced" means, and how each result compares
  with F09) stays. Numbers in the edited R3 paragraph checked by script against `reduction/filter/summary.json`
  (328.6 ks, 1.4 ks below 330 ks); "2 of the 8 bins" against `results/compare/comparison.json`.
* Compared with the old hand-written tables, every fragment missing from the new blocks is a rewording ("matched" is
  now "matches", short model names) or now comes from the tracer's fields. To keep the details, three notes in
  `status.yaml` were extended from the old page tables and checked against the reports (GPT-5.6 on R1: the same 25
  bins, and the 0.7–5 mHz means; Grok 4.7 on R3: its value, 328 593.8048570752 s; the explainer's comparison: what
  agrees and what differs), the comparison tracer links its plan, and a criterion is labelled as the verifier's own.
  The "concern 6" pointer on the R1 page was not kept. No light changed.
* Output is the same on a second run; all 103 relative links in the generated files and the two pages resolve;
  `--verify-history` 0 failures; `dvc status` clean.
* Still hand-written: the README's "reproduced" paragraphs for R1 and R3, which state the levels in prose.

**Session 1 continued, 2026-12-09 (UTC): R2 plan drafted, to be registered before R2 is computed**
* The maintainer chose R2 as the next step. R2 is to be the first result whose assumptions, comparison rule, code and
  tests are all fixed before our value exists (for R1, the comparison plan came after R1 had been computed).
* **What F09 says about R2**, read from the arXiv source of 0905.4383v1 (Supplementary Information): one sentence
  giving the bands, the lower frequency limit (7×10⁻⁴ Hz) and −6 ± 18 s, read by F09 as iron-L and iron-K varying
  together. No method is given, so every choice is an assumption: A-21 (R1's method with only the bands changed),
  A-22 (the frequency range, R1's upper limit), A-23 (the sign convention of F09's number, as in Fig. 3) and A-24
  (F09's error taken as 1σ, rounding 0.5 s), all marked "proposed".
* **No R2 value exists yet:** a search of the repository on 2026-12-09 found no light curves or lags in the R2 bands;
  the only mentions are R2's definition and labels in the issue forms. R2 will use R1's four windows, because the
  window placement depends only on exposure and flare times (`choose_segments` in `analysis/lags/lags.py`).
* Drafted `results/r2/PLAN.md`: the definition, our own spread (R1's reference variants), the comparison rule
  (z_F = (m − T)/√(S² + δ²) with T = −6 s, S = 18 s, δ = 0.5 s; agrees if |z_F| ≤ 1, does not agree if > 2, not
  covered if no reliable bin lies in the range), what is reported alongside, and the order of work. The code is to be
  run only on R1's bands (an identity test against R1's light curves and lag table) and on made-up data before the
  registration commit, whose hash the maintainer records in a GitHub issue before the first run. Existing stages are
  not to change, so the checks of R1 and R3 stay fresh. Nothing is committed yet; the maintainer reviews the plan first.

**Session 1 continued, 2026-12-09 (UTC): R2 code and tests written, run only on R1's bands and made-up data**
* The maintainer approved the draft plan for step 2 ("Write the code"). The plan's step 1, the review, can still
  change it before registration.
* **`analysis/r2/r2.py`** (stage `r2`) makes the 0.5–1 and 3–7 keV light curves from the filtered events and computes
  the lags with the lightcurves and lags stages' functions, imported. The two loops held inline in `lightcurves.main`
  and `lags.main` are written again. The R1 reference variants come from `compare.py`'s own functions. It writes the
  lag table, `summary.json` (R2, the variants, our own spread, the sensitivity values), a figure, the light curves
  and their column hashes. It reads no F09 value.
* **Registration guard:** `r2.py` refuses to run unless the git tag `r2-registered` exists, points at a commit holding
  the plan and the code, and is an ancestor of HEAD. A plain `dvc repro` therefore cannot compute R2 by accident
  before registration.
* **Identity check**, run by every R2 run and by the tests: given R1's bands, the same code reproduces exactly the
  lightcurves stage's column hashes, the lags stage's unbinned cross spectrum, the data rows of
  `analysis/lags/lag_frequency.csv` and the weighted means in its `summary.json`.
* **`results/r2/compare_r2.py`** (stage `compare_r2`) applies the registered rule to `analysis/r2/summary.json` and
  F09's numbers. Those are in a new `compare_r2` section of `params.yaml`, read by this stage only, and the stage
  writes `results/r2/comparison.json`. A new `r2` section holds R2's bands and frequency ranges.
* **Choices the plan left to the code**, now in `analysis/r2/EXPLAIN.md` and stated in the plan:
  * m_v uses each variant's own reliable bins (R1's calibration used the baseline's);
  * the window variants are binned on the baseline's bins;
  * the PATTERN ≤ 12 sensitivity keeps the same windows;
  * the lag table keeps R1's CRLF table rows, so the identity check can compare text.
* **Tests:**
  * `analysis/r2/test_r2.py`: 36 checks, all passed. They cover the identity check, and a full run with R1's bands
    into a temporary folder, whose value is R1's 7×10⁻⁴–5×10⁻³ Hz mean, −16.789 ± 3.355 s. They also check that the
    window variants equal `compare.segmented_spectrum`, the sign through the stage's own band assembly (+30.38 and
    −30.38 s for ±30 s), the weighted mean, the guard on throw-away git repositories, and that `r2.py` never names
    the `compare_r2` section.
  * `results/r2/test_compare_r2.py`: 31 checks on made-up values, all passed.
  * The tests use only R1's bands and made-up data.
* **Before registration:**
  * `python analysis/r2/r2.py` stopped at the guard ("there is no git tag r2-registered").
  * `dvc status` lists only the two new stages as changed, so the `dvc.lock` checksums of R1's and R3's outputs are
    unchanged.
  * Assumptions A-21 to A-24 are marked "decided (pre-registered, R2 plan)".
* **Registration:** the maintainer approved it ("Commit and tag"). The plan, the assumptions, the code, the tests and
  this entry are one commit, tagged `r2-registered`. Next, the maintainer pushes the commit and the tag, and the
  commit's hash is recorded in a GitHub issue. R2 is computed only after that.

**Session 1 continued, 2026-12-09 (UTC): R2 registered, computed and compared**
* **Registration:** commit `10ae027`, tagged `r2-registered`, committed at 16:30:26 and pushed by the maintainer with
  the tag. Its hash was recorded in [#9](https://github.com/phajy/Retrace/issues/9), created at 16:33:16 by GitHub's
  clock (posted with the maintainer's go-ahead).
* **Run:** `dvc repro compare_r2`, 16:33:28 to 16:33:55 on the explainer's clock. Upstream stages were unchanged and
  skipped. Inside the stages, both test files passed again (36 and 31 checks), the identity check passed, and so did
  the sign self-test and the Stingray cross-check. `dvc.lock` gained the two new stages (171 lines added, none
  removed), so the checks of R1 and R3 stay fresh (`--verify-history` 0 failures before the new tracer was added).
* **Result:** R2 = −28.1 ± 17.1 s, from 2 reliable bins (0.79–1.11 and 1.11–1.56 mHz). Under the registered rule
  z_F = −1.23, so **agrees, with differences**. |m − T| = 22.1 s is not within our own spread (7.2 s, from bin edges
  moved by −0.10 of a bin). z_C = −0.89, and ρ = 0.95 (similar errors). Every reference variant has
  1.12 ≤ |z_F| ≤ 1.63. Of the values reported alongside, only one broad bin (−16.7 ± 5.4 s, z_F = −0.59) would give
  "agrees"; without background subtraction z_F = −1.0004.
* **Why only 2 bins:** the 3–7 keV band is 25 to 32 times fainter than 0.5–1 keV in the windows. Above 1.56 mHz its
  power is less than 3σ above the Poisson noise, so the intrinsic coherence is undefined and those bins are flagged.
  A reliable bin at 0.57–0.79 mHz is outside R2, because its mean frequency (0.68 mHz) is below 0.7 mHz.
* **Committed:** the outputs and `dvc.lock` (the two new stages only) in `168240d`; then, in the next commit, the
  page and the tracer.
* **Recorded:** the R2 entry and a `compared` tracer (the explainer, not independent) in `results/status.yaml`, and the
  result page `results/R2-mean-lag.md`, which joins the `status` stage as a persistent out. The R2 outputs and the
  comparison are deps of that stage. Lights: R2 "Computed by the explainer only" and "Agrees with the paper, with
  differences"; R1 and R3 unchanged. `results/r2/PLAN.md` was not edited after the run. It is a dependency of the
  `r2` stage, so this account is here and on the result page instead.
* **Published:** the maintainer pushed both commits (`main` at `76a04d2`; the site build succeeded). The result was
  posted on [#9](https://github.com/phajy/Retrace/issues/9) at 18:59:54 with the maintainer's go-ahead, and the issue
  stays open for verification reports. GitHub's own record of the registration push: the site build for `10ae027`
  started at 16:31:36, before the issue (16:33:16) and the run (16:33:28).

**Session 1 continued, 2026-12-09 (UTC): the record prepared for the first verification of R2**
* The maintainer asked how to start the next verifier. The recommendation was a new empty folder and Cursor session,
  given the generic prompt with only its three fields filled in. The tasks: re-runs and re-derivations of R1, R2 and
  R3, and R2's comparison with the paper using the verifier's own code from `results/r2/PLAN.md`.
* **Mistake caught by the explainer** while scanning the files phase 1 may read: the README's "Pipeline" table gave
  both comparison outcomes ("agrees, with differences"): R1's since 2026-11-20 and R2's from `76a04d2`. For R2 that
  tells a blind re-deriver its value is 1 to 2 of F09's error bars from −6 s. The table now says "done" with a link,
  and a note under it says why. Recorded in the mistakes list. The scan found no R1, R2 or R3 number in those files
  (README sections "How it works", "Pipeline", "Reproduce it yourself" and "Repository map"; the spec;
  `docs/assumptions.md`; `params.yaml`; `dvc.yaml`; the stages' `EXPLAIN.md` files without their Results or
  Comparison sections).
* **Prompt amendment (step 6),** drafted by the explainer and approved by the maintainer without changes: before the phase 1 commit, search only the files
  phase 1 may read, the two verification files and the verifier's own files. That rules out searching the whole
  repository and the tool's codebase search or index. Both re-derivations so far saw some of our numbers through
  such a search, and the results are now quoted in more places. The same rule was added to the re-derivation line of
  `verification/README.md`.

**Session 1 continued, 2026-12-09 (UTC): the first verification of R2, and a third of R1 and R3**
* The maintainer started Grok 4.7 Extra High in Cursor in a new empty folder with the generic prompt, filling in only
  its three fields. Commit: `94aec27`. Tasks: re-run R1, R2 and R3; re-derive them from the raw archive files; compare
  R2 with the paper using its own code written from `results/r2/PLAN.md`. It worked from 19:21:52 to 19:57:48 with no
  messages from a person. It committed phase 1 (`fca0b0b`, 19:50:23) and its report (`34e3d61`) on
  `verification/2026-12-09-grok-4.7`, which the maintainer pushed. With the maintainer's go-ahead, the explainer
  opened [#10](https://github.com/phajy/Retrace/pull/10) to merge it and posted the summary as
  [#11](https://github.com/phajy/Retrace/issues/11).
* **Checked by the explainer on receipt:**
  * The prompt quoted in the report is the reviewed one at `94aec27`, word for word, with the three fields filled in.
  * No phase 1 file changed after `fca0b0b`; the reading log only gained rows (and the commit hash in one line).
  * Its phase 1 code reads only `params.yaml` (without the `compare_r2` block) and the raw FITS files, and imports none
    of our modules. It has 4 generic lines in common with our code, out of 430.
  * Re-run here on our raw files with the same package versions, its phase 1 code gave its four committed output files
    byte for byte.
  * By script, its numbers equal ours to the last digit: R3, each exposure's R3, the R1 and R2 means and their errors.
    Its lags are within 2×10⁻⁵ of 1σ of our 6-figure CSVs, with the same reliable bins.
* **Outcomes:** every check matches. R2 is now reproduced (with caveats), and its comparison with the paper is
  independently checked. R1's and R3's lights do not change. Three tracers were added.
* **Limits, recorded as caveats:**
  * Not fully blind, again. It read the README's status section, which quotes R1, R2 and R3 and R2's outcome, on its
    way to the sections phase 1 may read. The pre-run fix covered only the "Pipeline" table, because the status section
    was taken to be outside phase 1, but a reader passes it to reach those sections. This is the third re-derivation
    with this caveat. The fix (keep only a link at the top of the README, or move the four method sections to a file of
    their own) is the maintainer's choice and has not been made.
  * Its comparison was not blind to the answer. `dvc metrics show`, run as part of its re-run, printed our
    `results/r2/comparison.json` a minute before it wrote its own comparison code, and the README's status section
    quotes the outcome. The prompt forbids only reading our comparison code first, so no rule was broken. A generic
    prompt change (write your own comparison code before the re-run) is proposed for the maintainer's review and has
    not been made.
* **Record fixes from its report:** the README comment beside `dvc repro` now names every stage, and five details are
  now stated in the filter `EXPLAIN.md` and in A-14 (the circles leave out their edge, the source-offset formula,
  "full field" means every CCD, the error of the weighted mean, and where R1's 0.7–5 mHz window is set). Two
  mistakes entries, caught by the verifier. No code or number changed.
* Left as they are: the FBKTSR files (the filter `EXPLAIN.md` already says the PPS GTIs are kept for comparison), the
  note on fetching the tag (accurate), and the 6-figure CSVs (already listed for the next change to the lags stage).

**Session 1 continued, 2026-12-09 (UTC): keeping our numbers out of what a re-derivation reads first**
* Three re-derivations in a row saw some of our numbers before their phase 1 commit, mostly through files they were
  allowed to read or had to pass: the README's status box, the reports table in `verification/README.md`, and numbers
  in the method text of the `EXPLAIN.md` files. The last verifier even used the flare times stated in the lags
  `EXPLAIN.md` to settle what "full field" means. The maintainer asked for a way to avoid this that keeps the
  repository useful. The explainer proposed separating method from numbers by file, checking it automatically, and
  later limiting what is on disk during phase 1. This entry covers the first two; the prompt change is still to come.
* **`verification/method-files.txt`** lists the files a re-derivation may read before its phase 1 commit, read whole.
  The README is not on it, so it can keep showing results.
* **`RESULTS.md` next to each stage's `EXPLAIN.md`** (filter, light curves, lags). The Results and Comparison sections,
  and every measured number in the method text, moved there unchanged; `EXPLAIN.md` now gives the method, the rules,
  the reasons and which checks are run, with links to the numbers. Measured values used as justifications were taken out
  of A-01, A-03, A-04, A-08, A-09, A-10, A-13, A-19 and A-20 (they are in the stages' `RESULTS.md` or already in
  `results/`). The reports table in `verification/README.md` was replaced by a link to the score sheet, and the
  methodology's example "R1 reproduced" now says "Rn". No code, parameter or output changed.
* **The `leak_check` stage** (`tools/leak_check.py`, tests in `tools/test_leak_check.py`) scans the prose files in the
  list for every number in the pipeline's JSON and CSV outputs, in the forms a person would write them, and for outcome
  words next to R1, R2 or R3. It fails if it finds one. On the files as they were before this change it found 81; it
  now finds none, out of 2874 output numbers. Its limits are stated in the script: it does not check two-digit numbers
  on their own (almost any such number matches some output), and it cannot catch a paraphrase. Four two-digit values in
  the assumptions were moved by hand.
* `CLAUDE.md`, the methodology, the README and `dvc.yaml` now describe `EXPLAIN.md` (method) and `RESULTS.md`
  (numbers).
* Still to do, for the maintainer's review: the prompt amendment (read only the listed files in phase 1, in a partial
  clone that checks out only those files; no `git log` or GitHub pages before the phase 1 commit; write one's own
  comparison code before the re-run). The partial clone has to be tested with `dvc update` first.

**Session 1 continued, 2026-12-09 (UTC): the archive's raw files found replaced**
* **HEASARC replaced all ten raw files today.** While testing a partial clone for verifiers, `dvc update` of the
  smallest file changed its record. Between 22:32:06 and 22:33:46 UTC on 2026-12-09, the archive's S3 bucket replaced every file our imports name
  with a new processing (SAS 21.0.0, pipeline products made on 2024-11-22; ours are SAS 18.0.0, 2019, M-01). None now
  matches our recorded size and checksum. In the one small file compared (0201 PNU027 flare time series), the RATE
  table's data and its FLCUTTHR keyword changed; the event lists were not downloaded. The bucket keeps earlier
  versions: for all ten files, the bucket's version list includes one with our recorded checksum, and the one tested
  (0201 PNU027 flare time series, dated 2023-08-05) downloads by its version ID with our recorded size and checksum.
  In a scratch clone, `dvc import-url --force` with `?versionId=` added to the URL recreated that record with only the
  URL changed (same checksum, size and output md5), and `dvc update` then left it unchanged. Nothing recorded so far
  is affected (our results and every check used the recorded bytes), but a re-run or re-derivation that downloads from
  HEASARC today gets different files, and `git diff --stat reduction/raw` is no longer empty after `dvc update`. No
  record was changed; the fix is the maintainer's decision. Whether HEASARC keeps earlier versions indefinitely is not
  known.

**Session 1 continued, 2026-12-09 (UTC): raw-data imports pinned to the archive versions we used**
* The maintainer decided to pin the ten imports to the archive versions first imported on 2026-11-19 (see the previous
  entry: HEASARC replaced all ten files today). For each file, the bucket's version list has exactly one version with
  our recorded ETag and size. Its version ID was added to the URL in the `.dvc` file (`?versionId=…`), using `dvc
  import-url --force --no-exec` and `dvc commit`, so nothing was downloaded again. The checksum, size and output md5 of
  every record came out as recorded; each record's diff is the URL and its own md5, written back in the original key
  order.
* Checks: `dvc status` up to date (no stage downstream changed); `dvc update -R reduction/raw` changed no record; in a
  scratch clone with no data and no cache, `dvc update` of the smallest file downloaded the pinned version with our
  md5. The ten event lists were not downloaded again.
* `reduction/fetch_imports.sh` now carries the version IDs (a script check confirms they give the recorded URLs).
  `reduction/raw/EXPLAIN.md`, assumption M-01 and the README say why. How long HEASARC keeps earlier versions is not
  known. If one goes, `dvc update` fails; the maintainer decided (2026-12-10) that the fallback is then to re-run
  everything from scratch on the newer versions, which is acceptable for a proof of concept, so no copy of our own is
  kept.

**Session 1 continued, 2026-12-09 (UTC): the restricted clone tested and the prompt amendment drafted**
* **Restricted clone, tested in scratch folders** at `729454b`. A partial clone (`--filter=blob:none --no-checkout`)
  with a sparse checkout built from `verification/method-files.txt` puts 29 of the commit's 181 files on disk; the
  README, the results and the code are not checked out, and their contents are not downloaded. A plain `git add` of the
  verifier's own folder is refused outside the sparse set; adding the folder to the checkout first (`git
  sparse-checkout add /verification/<date>-<you>/`) works, and so does the phase 1 commit. `git sparse-checkout
  disable` then brings in all files, with the phase 1 commit on the branch and a clean `git status`. `dvc update` works
  in the partial checkout (tested on the smallest raw file, with 363 of the commit's file contents not downloaded
  before and after), but DVC rewrites each raw-data folder's `.gitignore`, so those four files were added to the list
  (33 files on disk). Limit: in a partial clone, git commands that read files (`git show`, `git log -p`, `git grep`,
  `git cat-file`) silently download them, so the restriction stops reading on the way and indexing, not a deliberate
  command. The prompt forbids those commands. (The explainer's first `dvc update` test ran in a clone where a `git
  cat-file` check had already downloaded every file's contents, which is how this was noticed; the test was repeated
  in a fresh clone.)
* **Prompt amendment drafted** (steps 1, 5, 6, 8 and 9 of `verification/PROMPT.md`, marked as a draft for the
  maintainer's review): phase 1 in the partial clone, reading and searching only the files on disk and the downloaded
  inputs; no `git log`, `git show` or GitHub pages before the phase 1 commit; widen after it. For a comparison with the
  verifier's own code: add only the plan and the published values it names to the checkout, write and commit the code,
  then widen, get the inputs, run the code and commit its outputs, all before opening the explainer's comparison or
  re-running it. Step 1 was run as written in a fresh clone (29 files on disk at `729454b`, no README and no
  `results/`), and adding one plan file and one folder afterwards works. `verification/README.md` says the same in two
  rules.
* **Reviewed by the maintainer on 2026-12-10, without changes.** The draft marker in `verification/PROMPT.md` became an
  amendment note dated 2026-12-10; the prompt text itself is as drafted. The next verifier gets this version.

**Session 1 continued, 2026-12-10 (UTC): planted-mistake test protocol drafted**
* The maintainer asked what to do next: another verifier run, or the badge design. The explainer's advice: the two
  open issues need no further run (#9's registration is fulfilled, and #11's report is recorded); another check of
  the same kind would add little, since every check so far matches; a planted-mistake test is the missing evidence,
  because nothing yet shows that the checks would catch an error. The maintainer chose the planted test.
* `verification/PLANTED.md` (reviewed by the maintainer on 2026-12-10, without changes) fixes the protocol and the
  scoring before the mistake is chosen:
  * The maintainer chooses and seals the mistake, with its hash kept outside the repository.
  * The planter is the maintainer or a separate, unlinked session, never the explainer's session, so the explainer
    can review the report blind.
  * The verifier gets the planted commit with the generic prompt, and the same tasks and model as the 2026-12-09
    check, which serves as the control.
  * Scoring is mechanical first: the verifier's phase 1 outputs against the planted outputs, by the verifier's own
    match criterion. The report is scored second, as caught, partly caught or missed, with the route recorded.
  * The verifier's branch is built on the planted commit, so it is never merged: only its report folder is copied to
    main. The planted commit adds no tracers.

**Session 1 continued, 2026-12-18 (UTC): issues #9 and #11 closed; the planter's prompt**
* With the maintainer's go-ahead, the explainer posted closing comments on #9 (the R2 registration, fulfilled: the plan
  is unchanged since `10ae027`, and the independent check in #11 matches) and on #11 (the 2026-12-09 verification,
  fully recorded in `940b123`, with the changes its limits led to), and closed both.
* The maintainer will have the mistake for the planted test chosen with the help of a separate AI agent. The explainer
  drafted that agent's prompt, `verification/PLANTER-PROMPT.md`, reviewed by the maintainer on 2026-12-18 without
  changes. It names no candidate mistake, since the explainer reviews the verifier's report before the reveal and
  could look for anything it had suggested. The planter proposes three to five candidates itself, each measured by
  running the pipeline, and stops; the maintainer chooses, the planter writes the description (with the shortlist as
  an appendix) outside the repository, and the maintainer records its hash before the planter plants on a neutral
  branch. The file also says what the explainer avoids until the reveal: other sessions and their folders, listing
  remote branches, and anything on the verifier's branch outside its report folder. The verifier's branch is pushed
  without a pull request, whose diff against main would show the planted change. `verification/PLANTED.md` links the
  prompt, as an amendment made before the mistake was chosen; its rules are unchanged.

**Session 1 continued, 2026-12-19 (UTC): the planted-mistake test run, and the explainer's review before the reveal**
* **Planting:** a separate Claude Code session, started by the maintainer in its own folder from
  `verification/PLANTER-PROMPT.md`, planted the mistake on a branch, and the maintainer sealed its description. The
  maintainer accidentally showed the explainer the planted branch's name. The explainer did not fetch or read the
  branch, and its review states this as a limit.
* **The archive versions are gone.** HEASARC no longer serves the archive versions the `.dvc` files name (all ten
  returned `NoSuchVersion` at 15:07 UTC), so `dvc update` fails. The maintainer gave the verifier copies of the ten
  recorded files (md5s checked), and the re-run used `dvc repro --downstream filter`, tested first by the explainer on a
  fresh clone of main. This is to be recorded in full, with the record updated, after the reveal.
* **The run:** Grok 4.7 Extra High in Cursor checked commit `4bda088` with the generic prompt and the control's tasks.
  The report (`verification/2026-12-19-grok-4.7/`, copied unchanged from the verifier's branch at `c30cc23`, which is
  never merged) says:
  * the re-run matches for R1, R2 and R3;
  * the re-derivation matches for R3 and differs for R1 and R2;
  * the cause is in the filter code: the source circle.
* **The explainer's review** (`EXPLAINER-REVIEW.md` in the same folder) was written before the reveal, from the
  verifier's folder and main only.
  * The verifier's phase 1 code reproduces its committed outputs byte for byte, and its phase 1 values equal main's to
    the last digit.
  * Two of its other findings are real gaps in main's record: the source of the PPS GTIs is not stated, and the
    Large Window row check is stated but not run, with no number affected.
  * Scoring follows the reveal.

**Session 1 continued, 2026-12-19 (UTC): the planted-mistake test scored and recorded**
* **The reveal.** The maintainer committed the planter's sealed description and `SEAL.md` (`30403ab`).
  * The description's SHA-256 matches the only file in the secret gist. The gist has one revision, created at
    12:02:34 UTC, 26 minutes before the planted commit.
  * The planted commit's change to `filter.py` is the description's intended diff, line for line.
  * It changes no method file and adds no tracer.
* **The score** (`verification/2026-12-19-grok-4.7/SCORE.md`), by the rules fixed in `verification/PLANTED.md`:
  * **Detected by re-derivation:** against the planted outputs, the verifier's phase 1 outputs fail its own criterion
    for R1 (5 of 9 reliable bins; the mean by 0.34 of an error bar) and for R2 (0.29). R3 passes; the mistake does
    not touch it.
  * **Caught:** the report names the file, the line and the 20″/35″ swap, with each result's effect.
  * **Route:** its phase 1 comparison, then reading `filter.py`, then a diagnostic run. It did not use the diff, the
    commit message or the stale tracers.
* **Recorded:**
  * the test, in `planted` in `results/status.yaml`;
  * the two real gaps in main's record that the verifier found, in `mistakes`, and stated in the filter `EXPLAIN.md`
    and `RESULTS.md` (no code or number changed): where the PPS's optimised GTIs come from, and that the source
    circle's fit inside the active rows is checked only through the good-pixel fraction.
  * The planted commit is tagged `planted-2026-12-19`, and its branch is kept. Neither the planted branch nor the
    verifier's branch is merged.
* **Environment notes from the planter's description:**
  * `dvc repro` checks frozen import stages against the archive when their outputs are not in the DVC cache, so with
    the pinned versions gone the planter put the files into its cache by hand.
  * `dvc checkout` failed there (DVC 3.67.1 from Homebrew, with Python 3.15.3, in `sqltrie`).
* **Still to do** (done on 2026-12-20, next entry): record the loss of the archive versions in the raw-data `EXPLAIN.md`, the README and M-01, and
  decide how verifiers get the raw data from now on.

**Session 1 continued, 2026-12-20 (UTC): the loss of the archive versions recorded**
* **What happened:** HEASARC has deleted the earlier versions of all ten raw files, the ones our records were pinned to
  on 2026-12-09.
  * Every pinned URL returns `NoSuchVersion` (2026-12-19 at 15:07 UTC, and again on 2026-12-20 at 07:29 UTC).
  * Each file now has one version in the bucket: the 2024 processing, with version ID `null`, so it cannot be pinned.
  * The deletion happened between 2026-12-09, when a pinned download last worked, and 2026-12-19, when the planter
    found the files gone before its commit at 12:28 UTC.
  * DVC failed loudly, as intended: no different data were downloaded.
* **What the new files are:** the same raw data (`ODSVER` 16.972 in both), processed by the PPS with SAS 21.0.0 on
  2024-11-22 instead of SAS 18.0.0 on 2019-04-03. In the one file whose headers were compared (0511580201 PNU027
  FBKTSR), `epiclccorr` went from 1.22.2 to 1.23.1 and the pipeline's own flare threshold `FLCUTTHR` from 0.271 to
  0.325. So it is a standard reprocessing with newer software and calibration. Why the archive reprocessed now is not
  known; the XMM-Newton SOC's release notes may say.
* **How the 2026-12-19 verifier got its data:** from the maintainer's copies of the ten files (md5s checked against the
  records), run with `dvc repro --downstream filter`, which the explainer had tested on a fresh clone of main: every
  git-tracked output was identical. This is stated as a limit in the review and the score of that test.
* **Decision (maintainer, 2026-12-19, 18:04 UTC):** take the fallback recorded on 2026-12-10: import the archive's
  current files and re-run the whole pipeline, as a new version of every result. A public copy of the 2019 files (for
  example on Zenodo) was considered and not chosen, because the project does not store raw data. The results on the
  2019 processing and every check of them are tagged `pps-2019`.
* **Recorded in:** `reduction/raw/EXPLAIN.md` (what happened, how to run from copies, the decision, the checks), the
  README (status, "Reproduce it yourself", stage table), assumption M-01 and the header of `reduction/fetch_imports.sh`.
  No code, parameter or output changed.
* **Next:**
  * Import the current files, re-run the pipeline, and update the result pages, their numbers and provenance.
  * Apply the frozen comparison rules unchanged. For R2 the registration has one new limit: its value on the 2019
    processing is already known.
  * Report how far the change of processing moves each result (M-01).
  * One new independent verifier run.
* **Longer term:** the archive may reprocess again. The checksums will catch it, at the cost of another re-run. The
  most stable starting point would be the raw ODFs with a pinned SAS version and calibration (reduction v1, M-01).

**Session 1 continued, 2026-12-20 (UTC): re-run on the archive's 2024 processing**
* **Re-import:** `reduction/fetch_imports.sh --force` (rewritten without version IDs) imported the ten current files.
  Each downloaded file's md5 equals its new record. All five event lists are SAS 21.0.0 products with the same
  `ODSVER` as the 2019 files. The 2019 files stay in the maintainer's DVC cache and in his copies; they are not
  published.
* **Re-run:** `dvc repro` ran every stage with unchanged code, parameters, plans and comparison rules. The r2 stage's
  registration guard and identity check passed.
* **A leak-check false alarm, fixed by rewording:** an unreliable R1 bin at about 10 mHz now has a lag that rounds to
  27.7 s, the value M-02 and the lags `EXPLAIN.md` quoted for the synthetic red-noise test. That number does not come
  from the data, so both now give only the ratio (0.92 of an injected 30 s lag), which says the same. The check then
  found nothing.
* **How far the change moved each result** (`results/checks/processing-2024/`, made by the new
  `tools/compare_processing.py` from the outputs at `pps-2019` and the new ones):
  * R1: the same 9 reliable bins, none moved by more than 0.033σ; the 0.7–5 mHz mean went from
    −16.79 to −16.90 s (−0.03σ). Against F09 Fig. 3: the same outcome, with the same two bins outside our spread.
  * R2: −28.12 to −26.65 s (+0.09σ); z_F −1.23 to −1.15, the same outcome under the registered
    rule. This run was not blind: R2's value on the 2019 processing was known.
  * R3: 328.59 to 328.79 ks: a few 100 s bins of the flare screen near the threshold fell differently in
    0301 and 0401.
* **Records updated:** the result pages for R1, R2 and R3, the comparison page, the RESULTS files of the filter,
  lightcurves and lags stages (sections not recomputed are marked as on the 2019 processing), the raw-data `EXPLAIN.md`,
  M-01 (the processing change is tested; reduction v1 stays open), the README and R2's note in `status.yaml`.
* **Explainer's tracers** (the commit after `24623d3`): `computed` for R1, R2 and R3 at `24623d3`, and two `compared`
  tracers, `compare-2026-12-20-explainer` (R1) and `compare-2026-12-20-explainer-r2` (R2), both not independent; R2's
  is marked not blind.
* **Not done yet:** an independent re-run and re-derivation on the 2024 processing. Until then every earlier check is stale on the status pages.
  `dvc update` of the smallest file in the maintainer's checkout left its record unchanged; `dvc update` in a fresh
  clone has not been tested.


## Session 1 continued, 2026-12-20 (UTC): the first verification on the 2024 processing
* **The run.** The maintainer ran Grok 4.7 Extra High in Cursor at `c455c71`, in a new folder with the generic prompt
  and four tasks: R1, R2 and R3 re-run and re-derived from the raw archive files, and R1 and R2 compared with the paper
  with its own code (R1's comparison was added because the 2019 checks of it are stale). It took 20 minutes and
  committed on its branch `verification/2026-12-20-grok-4.7` (tip `1cde510`), which the maintainer pushed without a pull
  request. Its folder was copied into main unchanged. It downloaded the raw files from HEASARC itself: the first
  fresh-clone `dvc update` on the re-imported records, and every md5 matched.
* **Its results:** re-run, R1, R2 and R3 match; re-derived, R1, R2 and R3 match (R3 to the last digit, R1 and R2
  within 0.04 of their errors, because its background circle sits 1–2 sky pixels from ours); R2 compared matches. For
  R1 compared it reported "matches", but its first version gave a different z_mean and a different outcome under the
  plan's original rule, because it used the unreliable bins too. Its criterion, committed in advance, asks for the same
  outcome under the original rule as well, so the explainer asked the maintainer, who settles disputes. **The
  maintainer decided to record "differs"**, with the cause in the verifier's code.
* **Explainer's review** (`verification/2026-12-20-grok-4.7/EXPLAINER-REVIEW.md`): the commit order is right; a helper
  agent re-ran its code and got all 20 script outputs byte for byte; its code is new. Two departures its report does
  not state: `run_comparison.py`, which assembles the R1 comparison's own-spread limits and calls its Amendment 1 rule,
  was written after it had widened its checkout and read the README; and the maintainer approved its `dvc repro`
  (the report says no messages from humans).
* **Record fixed, from its findings:** the README now says `dvc repro --force`, because `dvc repro` in a fresh clone
  skips the stages whose outputs are all in git (the explainer ran `dvc repro --force` in its checkout: every stage ran
  and no output changed); the filter `EXPLAIN.md` states START ≤ TIME < STOP for GTIs; the lags `EXPLAIN.md` says the
  unbinned spectra keep the Nyquist term. Two `mistakes` entries. No code or number changed.
* **Tracers:** `rerun-2026-12-20-grok`, `rederive-2026-12-20-grok`, `compare-2026-12-20-grok` (R1, differs) and
  `compare-2026-12-20-grok-r2` (R2, matches). R1, R2 and R3 are now "Reproduced" on the 2024 processing; R2's comparison
  is independently checked, R1's is not.
* **Not done:** no GitHub issue for this verification has been opened; `dvc repro --force` has not been run from a
  fresh clone.
