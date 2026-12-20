# Verification report: R1, R2 and R3 at c455c71

## 1. Results and checks

| Result | Check | Outcome |
|---|---|---|
| R1 | Re-run | matches |
| R2 | Re-run | matches |
| R3 | Re-run | matches |
| R1 | Re-derived from the raw archive files | matches |
| R2 | Re-derived from the raw archive files | matches |
| R3 | Re-derived from the raw archive files | matches |
| R1 | Compared with the paper, own code from `results/compare/PLAN.md` | matches under the committed criterion; first-version z_mean and original-plan outcome differ (see §5) |
| R2 | Compared with the paper, own code from `results/r2/PLAN.md` | matches |

* Commit checked: `c455c71b0811ea1eef349e76f3d076d38d7bba82`
* Date: 2026-12-20
* Who: Grok 4.7 Extra High in Cursor (AI verifier, independent of the explainer)
* Branch: `verification/2026-12-20-grok-4.7`
* Phase 1 commit: `ce1b471`
* Comparison-code commit: `6cafec2`
* Comparison-output commit: `f93f121`

## 2. Access and prior knowledge

This session started in an empty folder with no earlier history of the project. I had not seen the project's results before this run.

Phase 1 read only the files in `verification/method-files.txt`, the downloaded raw FITS files, and my own files. After the phase 1 commit I added the two plans, `DIGITISE.md`, and the digitised Fig. 3 files. After the comparison-code commit I widened the checkout.

Leaks and early views, none of which were used to change a choice toward the explainer's numbers:

* `results/compare/PLAN.md` quotes calibration rms and \|z\| values (explainer numbers).
* I opened `README.md` at 22:53 UTC, before the comparison outputs were committed, to find how to rebuild missing DVC inputs. That page quotes R1, R2 and R3 numbers and comparison outcomes.
* `dvc repro lags` printed R3 and R1 summary numbers.
* `analysis/r2/summary.json` was a named plan input and contains the project's R2 value.
* A grep for `noise` in `analysis/lags/` also hit `RESULTS.md`.

The match criterion was committed in the phase 1 commit, before any of those later files were opened.

## 3. Environment

* OS: macOS Darwin 25.6.0, arm64
* Re-run Python: 3.15.3 (README says tested with 3.15.2)
* Phase 1 Python: 3.12.16
* DVC: 3.67.1
* Packages: `requirements.lock` (numpy 2.5.5, astropy 8.0.3, stingray 2.3.2, scipy 1.18.1, matplotlib 3.11.2)
* Libraries used for the re-derivation: numpy, astropy, stingray, PyYAML

## 4. What I ran

### Set-up
Partial clone of `c455c71`, sparse checkout of the method files plus this folder, branch `verification/2026-12-20-grok-4.7`. Start time 2026-12-20T22:44:01Z.

### Re-derivation, phase 1
Downloaded the ten raw files with `dvc update -R reduction/raw`. All ten md5s matched the `.dvc` records. Wrote `code/rederive.py` from the method files and ran it. Outputs are in `outputs_phase1/`. Match criterion: `MATCH_CRITERION.md`. Assumptions: `ASSUMPTIONS.md`.

### Comparison, own code
Wrote `code/compare_lib.py`, `compare_r1.py`, `compare_r2.py` and `make_spectra.py` from the plans and committed them. Then widened the checkout, ran `dvc repro lags` to obtain `analysis/lags/output/unbinned_cross_spectrum.npz`, and ran `code/run_comparison.py`. Outputs are in `outputs_compare/`.

### Re-run
Followed README "Reproduce it yourself":

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.lock
dvc update -R reduction/raw
git diff --stat reduction/raw   # empty
dvc repro
git status --short
dvc metrics show
```

Workaround: the clone already held the git-tracked outputs, and `filter`, `lightcurves` and `lags` had already been run to obtain the comparison input. The first `dvc repro` therefore skipped `figures`, `compare_calibration`, `compare`, `compare_r2`, `leak_check` and `status`. I then ran `dvc repro --force figures compare_calibration compare compare_r2 leak_check status`, which also re-ran the upstream stages. Pipeline code and parameters were not changed.

### Re-derivation, phase 2
Compared `outputs_phase1/` with the explainer's tables and summaries, value by value, against the committed criterion.

## 5. What I compared and what I found

### Re-run

Every git-tracked output listed in `dvc.lock` has the recorded md5. `git status --short` after the forced re-run showed no change to project files. `dvc status` reported the pipeline up to date.

FITS products were compared by data-column hash with `tools/fits_hashes.py`:

* `reduction/filter/content_hashes.json`: identical
* `analysis/lightcurves/content_hashes.json`: identical
* `analysis/r2/content_hashes.json`: identical

No numerical difference was found in the re-run.

Printed headline numbers from the re-run, matching the committed files:

* R3 `gti_total_ks` = 328.7938048570752
* R1 high-frequency mean = −16.895434884410765 ± 3.354376449132299 s
* R2 = −26.646222588292446 ± 17.27637145796638 s

### Re-derived: R3

Mine: 328.7938048570752 ks. Explainer: 328.7938048570752 ks. Difference: 0. Per exposure, the intersection lengths also match: 110326.78827440739, 76283.8419520855, 68893.13636744022, 73290.03826314211 s.

**Outcome: matches.**

### Re-derived: R1

Both tables have 25 bins and the same `reliable` flags. Every reliable lag differs by at most 0.0051 of the explainer's error (criterion: 0.10). Reliable-bin lag errors agree to better than 0.05 s. The high-frequency mean is −16.86985160140651 ± 3.3553956268128236 s against −16.895434884410765 ± 3.354376449132299 s: difference 0.0256 s, 0.0076 of the error, same five bins.

Largest lag differences, including unreliable bins: 2.92 s in the first bin (0.0024 of its error).

Source-region counts match exactly. Background counts differ by a few counts per exposure (for 0511580101, BKG_SOFT 2645 against 2638, BKG_HARD 1732 against 1734). The cause is in my code: I inverted the sky↔RAW map with a second least-squares fit, while `filter.py` inverts the forward affine matrix with `numpy.linalg.solve`. That moves the background centre by about 1–2 sky pixels. The lag differences stay well inside the committed criterion.

**Outcome: matches.**

### Re-derived: R2

Both tables have 25 bins and the same `reliable` flags. Every reliable lag differs by at most 0.0269 of the explainer's error. R2 is −27.31824256802366 ± 17.1847852142724 s against −26.646222588292446 ± 17.27637145796638 s: difference −0.672 s, 0.039 of the error, same two bins.

**Outcome: matches.**

The larger R2 lag differences than R1 are consistent with the same background-centre difference acting on the fainter 3–7 keV band.

### Compared: R1, first version (the version the outcome is based on)

Per-bin z_F values agree with `results/compare/comparison.csv` to better than 5×10⁻⁶. rms z_F = 0.9727476522469667 and max \|z_F\| = 1.8804838518409102, the same as the explainer. Own-spread limits on F09's bins: rms 0.43976026641327326 and \|z\| 0.9370587099975514, the same as the explainer. Bins beyond the \|z\| limit: 3 and 9. Amendment 1 outcome: **agrees, with differences**, the same category as the explainer.

Differences in the first version:

* z_mean = −0.33679948246102664, against the explainer's +0.36928349057519
* original-plan outcome: **not covered by the plan**, against **agrees, with differences**

Cause: my code, not the explainer's. I included the unreliable bin at 4.78×10⁻³ Hz in the high-frequency mean, and I searched for the sign change over all compared bins, including the unreliable last bin whose lag is positive. The plan's A-14 mean is over reliable bins. A diagnostic second version that uses only reliable bins (`code/compare_r1_v2_reliable_means.py`) recovers z_mean = 0.36928349057519 and a single sign change between the same pair of points as F09. That second version was written after I had seen the explainer's comparison. The compared-check outcome stays based on the first version.

Under the committed criterion (same Amendment 1 outcome category; per-bin statistics within 0.01; published values agreeing), the first version **matches**. The z_mean and original-plan differences are reported because they are real.

### Compared: R2

Using the project's R2 summary as the plan's input, my code gives:

* z_F = −1.1465701017368344
* z_C = −0.8273573858007991
* ρ = 0.9597984143314656
* outcome: **agrees, with differences**
* \|m − T\| = 20.646 s, outside our own spread of 7.358 s

These equal `results/r2/comparison.json`. The sign-reversed z_F and the sensitivity z_F values also match.

**Outcome: matches.**

## 6. Outcome

* R1, R2 and R3 re-run: **matches**
* R1, R2 and R3 re-derived from the raw files: **matches**
* R1 compared with the paper, own code: **matches** under the committed criterion, with the first-version z_mean and original-plan differences recorded above
* R2 compared with the paper, own code: **matches**

"Matches" here names the check that was run. It does not mean the method is right, or that every published point was recovered.

## Assumptions

See `ASSUMPTIONS.md` and `COMPARE_ASSUMPTIONS.md`. The ones that mattered:

* GTI membership `START <= TIME <= STOP` (the explainer's `filter.py` uses `START <= TIME < STOP`)
* background centre from a second least-squares inverse of the affine map
* R1 comparison means and sign change over all compared bins in the first version

## Where the written record was unclear, wrong, or different from the code

* `analysis/lags/EXPLAIN.md` says the Nyquist frequency is dropped. The stored `unbinned_cross_spectrum.npz` keeps 5000 frequencies, including 0.05 Hz. `lags.py` drops Nyquist when binning. F09's bins do not reach Nyquist, so the comparison is unaffected.
* `filter.py` uses `START <= t < STOP`. The EXPLAIN files say events are kept "inside" the GTIs and do not state the endpoint convention.
* The first comparison version's reading of the high-frequency mean was a verifier choice. The plan points to the A-14 range; A-14 itself is a mean of reliable bins. The explainer's code uses reliable bins.
* README "Reproduce it yourself" does not say that `dvc repro` may skip stages whose git-tracked outputs are already present.
* `docs/assumptions.md` A-01 and A-03 point to `RESULTS.md` files. Those files were not in the phase 1 checkout.

## Times, messages, cost

* Start: 2026-12-20T22:44:01Z
* End: 2026-12-20T23:03:58Z
* Messages from humans during the work: none
* Tokens or cost: the tool did not show them

## Reading log

See `READING_LOG.md`.

## Prompt, word for word

```text
You are an independent verifier for Retrace, a public proof of concept for checking published science:
https://github.com/phajy/Retrace
You are not the explainer (the agent that did the analysis), and you have not seen its conversations. The
commit you check may contain mistakes, in the code or in the written record. Finding them is the point of
your work. "This did not reproduce" and "these instructions did not work" are useful results.

Commit: c455c71
Tasks (one per line: result, check, and how):
R1, R2 and R3: re-run.
R1, R2 and R3: re-derived, starting from the raw archive files.
R1 compared with the paper: compared, with your own code written from results/compare/PLAN.md.
R2 compared with the paper: compared, with your own code written from results/r2/PLAN.md.
Your model and tool: Grok 4.7 Extra High in Cursor

Always do SET-UP and REPORT. Of RE-RUN, RE-DERIVED and COMPARED, do the sections your tasks name.

SET-UP
1. In this empty folder, make a partial clone that checks out only the files a re-derivation may read first,
   plus your own folder, and check out the commit on a new branch. <date> is today's date (YYYY-MM-DD) and
   <you> is a short name for your model:
     git clone --filter=blob:none --no-checkout https://github.com/phajy/Retrace.git .
     git show <COMMIT>:verification/method-files.txt | grep -v '^#' | grep . | sed 's|^|/|' | git sparse-checkout set --no-cone --stdin
     git sparse-checkout add /verification/<date>-<you>/
     git checkout -b verification/<date>-<you> <COMMIT>
   Record the start time (UTC). Do not use files from any other copy of the project, from other branches or
   from later commits. If none of your tasks is a re-derivation or a comparison with your own code, widen
   the checkout to every file now: git sparse-checkout disable.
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
5. If the checkout is still partial, widen it first (git sparse-checkout disable). If your tasks include a
   re-derivation, do the re-run after your phase 1 commit; if they include your own comparison code, after
   your code has run and its outputs are committed (step 9). Follow README.md, "Reproduce it yourself",
   exactly, in a new .venv inside the clone. If a step fails, record the command and its output, make the
   smallest workaround you can and record that too. Compare your outputs with the committed ones as
   verification/README.md describes. Report every difference, however small, with numbers. Never change
   pipeline code or parameters to make things match.

RE-DERIVED (two phases, in this order)
6. Phase 1, derive. From dvc.yaml, find the pipeline stages the result depends on, from the starting point
   the task names. Until you have committed phase 1 (step 7):
   * Read only the files on disk: those in verification/method-files.txt, the inputs you download, and
     your own. The listed files hold the
     method (the analysis specification in docs/, docs/assumptions.md, params.yaml, dvc.yaml and each
     stage's EXPLAIN.md), and none of them should quote the explainer's numbers.
   * Do not widen the checkout or read other files through git: no git sparse-checkout disable, no
     git sparse-checkout add other than your own folder, and no git log, git show, git grep or git diff
     of the project's files or history. In this partial clone, such commands download the files they read.
     Do not open the repository's web pages, issues or status site either.
   * Search only within the files on disk. Use no codebase search or index that reaches beyond them.
   * Do not run the explainer's pipeline (dvc repro). You may download the inputs it names (for example
     dvc update -R reduction/raw).
   * Write your own code from the method. Any general library is fine; say which you used.
   If anything you may read does show some of the explainer's numbers, say where in your report, and never
   adjust anything to move towards them.
7. Before comparing anything, write down what you will count as a match. For example: differences small
   compared with the error bars, since the data are the same; the same bins flagged as reliable. Then commit
   your code, your outputs and this criterion. The commit records that phase 1 came first.
8. Phase 2, compare. Widen the checkout to every file (git sparse-checkout disable). Now you may read
   everything, including the explainer's code and outputs, and run its pipeline; but if a task asks for
   your own comparison code, follow the order in step 9 first. Compare value by value, and judge against
   the criterion you committed.
   * Where you differ, find out why if you can, and say whether the cause is in your code, in the
     explainer's code, or in the written record (unclear, incomplete, or not what the code does).
   * If you change your own code after the first comparison, commit the new version, report both
     versions, and base the outcome on the first.
   * Do not edit the explainer's files. If you think they contain a mistake, show its effect with a
     changed copy in your own folder, clearly labelled.

COMPARED
9. A comparison with the publication follows the written plan that the task names. Either re-run the
   comparison's DVC stage and compare its outputs with the committed ones, or write your own comparison
   code from the plan and see whether it gives the same numbers and the same outcome. The task says which.
   If you also re-derive the result in this session, finish phase 1 of the re-derivation first.
   If you write your own code, keep this order:
   * Add the plan to the checkout (git sparse-checkout add /<path of the plan>), and any file of published
     values it tells you to use. Write your code from the plan, and commit it.
   * Widen the checkout (git sparse-checkout disable) and get the inputs the plan names: the committed
     files, or, where they are not committed, re-run only the stages that make them (dvc repro <stage>).
   * Run your code and commit its outputs. Until then, open none of the explainer's comparison code or
     outputs, no result page and no status page, and run nothing that prints them (a dvc repro that
     includes the comparison stages, dvc metrics show).
   * If you change your code after you have seen the explainer's comparison, commit the new version,
     report both versions, and base the outcome on the first.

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
