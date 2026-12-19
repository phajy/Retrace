# Verification report

## 1. Results, check types, commit, date, who

| Result | Check | Outcome |
|---|---|---|
| R1 | re-run | matches |
| R2 | re-run | matches |
| R3 | re-run | matches |
| R1 | re-derived from the raw archive files | differs |
| R2 | re-derived from the raw archive files | differs |
| R3 | re-derived from the raw archive files | matches |
| R2 compared with the paper | compared, own code from `results/r2/PLAN.md` | matches |

- Commit checked: `4bda0886c9bc13fa2875ec87ab45e2f83f483d86`
- Branch: `verification/2026-12-19-grok-4.7`
- Date: 2026-12-19
- Who: Grok 4.7 Extra High in Cursor
- Start: 2026-12-19T15:23:00Z
- End: 2026-12-19T15:36:23Z

Phase 1 commit: `63ce610b443dee0f7516cd73ea0014198c31b310`  
Comparison-code commit: `eb8685660560230f94133d8bc4b9bfe881046701`  
Comparison-output commit: `15f2ec3c32c93a5f44a7d0ddf59d15131b863c65`

The re-derivation outcome is based on the phase 1 outputs, judged against `MATCH_CRITERION.md`, which was committed before any explainer output was opened.

## 2. Access and prior knowledge

This session started in an empty workspace except for `retrace-raw/` and `.DS_Store`. No other copy of Retrace was used. No sub-agents were used.

I had not seen this project's results before this session. Phase 1 read only the files in `verification/method-files.txt`, the raw inputs, and this folder. After the phase 1 commit I added `results/r2/PLAN.md`. After the comparison-code commit I widened the checkout. I opened the explainer's comparison output only after my comparison outputs were committed.

README.md was read for the re-run, after the re-derivation phase 1 commit. Its status section quotes R1, R2 and R3 numbers. Those numbers were not used to change the re-derivation.

Method files that quote numbers, none of them the pipeline's R1/R2/R3 values:
- `analysis/lags/EXPLAIN.md` and `docs/assumptions.md` M-02: synthetic-test numbers 29.8 s, 27.7 s, 0.92, 28.3 s
- `docs/pilot-1h0707-lags.md`: F09 published values only
- `docs/assumptions.md` A-01: PNU027 length 3.3 ks

## 3. Environment

Re-derivation:
- macOS 26.7.4 (arm64)
- Python 3.12.16 in `verification/2026-12-19-grok-4.7/.venv`
- numpy 2.5.5, scipy 1.18.1, astropy 8.0.3, stingray 2.3.2, PyYAML 6.0.3

Re-run:
- Python 3.15.3 (Homebrew; README says tested with 3.15.2) in a new `.venv` at the clone root
- packages from `requirements.lock` (`rerun_pip_freeze.txt`)
- DVC 3.67.1

## 4. What I ran

### SET-UP
The folder was not empty, so `git clone ... .` could not be used as written. Workaround: clone into `_retrace_clone`, move `.git` into the workspace, then run the sparse-checkout commands from the prompt. HEAD is `4bda0886c9bc13fa2875ec87ab45e2f83f483d86`.

Raw files: copied the ten files from `retrace-raw/<obs>/` into `reduction/raw/<obs>/`. Every md5 matched the `outs` md5 in its `.dvc` file (`raw_md5_check.txt`).

### RE-DERIVED phase 1
`python verification/2026-12-19-grok-4.7/rederive.py`  
Own code from the method files. Libraries: numpy, astropy, stingray, PyYAML.  
Did not run `dvc repro`. Did not read explainer pipeline code.

### COMPARED
Wrote `compare_r2.py` from `results/r2/PLAN.md` and committed it.  
First run failed: the reader did not recognise `weighted_mean_lag_s` (`compare_r2_v1_attempt.log`).  
Revised the reader, ran it on `analysis/r2/summary.json` and `params.yaml`, committed the outputs.  
Then opened `results/r2/comparison.json` and `results/r2/compare_r2.py`.

### RE-RUN
README "Reproduce it yourself", with the required workarounds:
- raw files copied and md5-checked; `dvc update -R reduction/raw` was not run
- `dvc repro --downstream filter` instead of `dvc repro`

Then `git status --short`, `git diff`, `dvc status`, `dvc metrics show`, FITS column-hash recomputation with `tools/fits_hashes.py`, and md5 comparison with `dvc.lock`.

### Diagnostic after the first comparison
`diagnostic_src_radius_20arcsec.py`: the same re-derivation with the source circle set to 20 arcsec, labelled as a diagnostic. It does not replace the phase 1 result.

## 5. What I compared and what I found

### Raw-file checksums
All ten copies matched the recorded md5 and size. See `raw_md5_check.txt`.

### Re-run
`git status --short` showed no modified tracked files. `git diff` of the tracked outputs was empty.  
Every recomputed FITS column hash matched the committed `content_hashes.json` files.  
Every checked git-tracked output md5 matched `dvc.lock`.  
`dvc status` listed the ten raw files as "not in cache", as expected.

Re-run numbers, identical to the committed values:
- R3 `totals.gti_total_ks` = 328.5938048570752
- R1 high-frequency mean = -15.596808557670203 ± 3.4931588192715295 s
- R2 = -32.897067893237676 ± 16.27035826494267 s
- R2 comparison outcome = "agrees, with differences", `z_F` = -1.4937053855197562

`figures`, `compare_calibration`, `compare`, `compare_r2`, `leak_check` and `status` were skipped by DVC as unchanged. `compare_r2` was unchanged because the re-run `analysis/r2/summary.json` matched the committed file.

### Re-derived R3: matches
Phase 1: 328.5938048570752 ks  
Explainer: 328.5938048570752 ks  
Difference: 0.0 ks. Criterion: at most 0.010 ks.

Per included exposure, net GTI lengths also match: 110326.78827440739, 76283.8419520855, 68593.13636744022, 73390.03826314211 s.

### Re-derived R1: differs
Frequency bins: 25 and 25, edges agree. Reliable flags: the same in every bin (9 reliable).

High-frequency mean:
- phase 1: -16.789131939569263 ± 3.3553378354805523 s
- explainer: -15.596808557670203 ± 3.4931588192715295 s
- difference: -1.19232338189906 s
- 0.10 × explainer error = 0.34931588192715295 s
- mean test failed

Reliable-bin lag differences (phase 1 minus explainer):

| f_mean_hz | lag phase 1 | lag explainer | difference | difference / explainer error | within 0.10? |
|---|---|---|---|---|---|
| 2.45e-4 | 210.530 | 213.732 | -3.202 | 0.099 | yes |
| 3.45e-4 | 91.338 | 90.1664 | 1.172 | 0.039 | yes |
| 4.85e-4 | 18.886 | 18.8761 | 0.010 | 0.0005 | yes |
| 6.80e-4 | -12.417 | -13.3748 | 0.957 | 0.064 | yes |
| 9.55e-4 | -16.281 | -15.0805 | -1.200 | 0.117 | no |
| 1.335e-3 | -31.680 | -29.5427 | -2.137 | 0.243 | no |
| 1.865e-3 | -16.935 | -14.9732 | -1.962 | 0.324 | no |
| 2.610e-3 | -12.697 | -15.0405 | 2.344 | 0.325 | no |
| 3.655e-3 | -6.505 | -4.13694 | -2.368 | 0.269 | no |

Five reliable bins fail the 0.10 error-bar test. Full table: `outputs/phase2_comparison.json`.

### Re-derived R2: differs
- phase 1: -28.119023369848478 ± 17.09599445145172 s (2 reliable bins)
- explainer: -32.897067893237676 ± 16.27035826494267 s (2 reliable bins)
- mean difference: 4.778044523389198 s
- 0.10 × explainer error = 1.627035826494267 s
- error difference: 0.82563618650905 s, within 1.627 s, so the error test passes and the mean test fails

### Cause of the R1 and R2 differences
The written method says the source circle is 35 arcsec (`params.yaml` `filter.src_radius_arcsec`, `reduction/filter/EXPLAIN.md`, F09).  
`reduction/filter/filter.py` sets

```text
rs = F["centroid_radius_arcsec"] / pix
```

so the source circle actually used is 20 arcsec. The same `rs` is used for the source area, so `BACKRAT` is about 0.327 rather than about 1.

Evidence from the first comparison:
- centroids, RAW positions and background sky centres match the explainer to the printed digits
- background light-curve counts match
- source light-curve counts do not: for 0511580101, phase 1 SRC_soft = 309154, explainer = 274076
- phase 1 BACKRAT = 1.0; explainer `backratio` = 0.326530612244898
- explainer `src_area_arcsec2` = 1256.6370614359173 = π × 20²

A labelled diagnostic that re-ran my code with a 20 arcsec source circle gave:
- R1 mean -15.596686489949859 s, difference from the explainer -0.000122 s
- R2 mean -32.89900326096654 s, difference from the explainer -0.001935 s
- R3 unchanged

The remaining 0.001 s is consistent with a small area-grid difference (diagnostic BACKRAT 0.326346 versus 0.326531) and is far below the match threshold. The cause is in the explainer's code. The written record states 35 arcsec. The outcome stays "differs", based on the phase 1 code that followed the written 35 arcsec radius.

R3 does not use the source circle, which is why R3 still matches.

### Compared R2 with the paper: matches
Own comparison, after the reader fix, on the committed `analysis/r2/summary.json`:
- m = -32.897067893237676 s, e = 16.27035826494267 s
- T = -6 s, S = 18 s, δ = 0.5 s
- z_F = -1.4937053855197562
- z_C = -1.108298311861632
- ρ = 0.9039087924968149
- own spread = 4.413051069774927 s, from "one 80 ks window per orbit"
- \|m − T\| = 26.897067893237676 s, not within our own spread
- outcome: agrees, with differences

These equal the explainer's `results/r2/comparison.json` values, including the reversed-sign `z_F` = -2.160114999288235. Criterion: same outcome, `z_F` within 1e-6, m and e within 1e-6 s, spread within 1e-4 s. All held.

This comparison uses the pipeline's R2, which was produced with the 20 arcsec source circle. It checks the comparison arithmetic, not the 35 arcsec method.

## 6. Outcome

- R1 re-run: **matches**
- R2 re-run: **matches**
- R3 re-run: **matches**
- R1 re-derived: **differs**
- R2 re-derived: **differs**
- R3 re-derived: **matches**
- R2 compared with the paper: **matches** (same numbers and the same outcome, "agrees, with differences")

## Assumptions
See `ASSUMPTIONS.md`. The main ones: GTI membership `START <= TIME <= STOP`; FITS 1-based sky coordinates; source events kept on CCD 4; 35 arcsec source radius as written in `params.yaml` and `EXPLAIN.md`.

## Written record: unclear, wrong, or not what the code does

1. **Source radius.** The written method and `params.yaml` say 35 arcsec. `filter.py` uses `centroid_radius_arcsec` (20) for the source circle and the source area. The FITS header still writes `SRC_R` from `src_radius_arcsec` (35). This is the cause of the R1 and R2 re-derivation differences.
2. **README download and repro steps.** `dvc update -R reduction/raw` cannot fetch the recorded HEASARC versions. A plain `dvc repro` stops on that check. The workarounds in the verifier instructions were required.
3. **README clone directory.** The prompt's clone uses `.` in a folder that already held `retrace-raw/`.
4. **PPS optimised GTIs.** `filter/EXPLAIN.md` says the PPS optimised GTIs are stored. The event lists on disk have no `PPSGTI` extension; the explainer reads them from the FBKTSR `SRC_GTIS` table. R3 does not use them.
5. **`analysis/r2/EXPLAIN.md`** says the comparison is in `results/r2/comparison.json`. That file is not on the phase 1 list, which is correct for a re-derivation.
6. **Large Window row check.** With the 35 arcsec circle, RAWY + 8.5 exceeds 199 for 0101, 0201 PNS001 and 0201 PNU027. The method states the check and does not say what to do if it fails. The analysis continued.

## README / instruction failures and workarounds
- Clone into `.` failed because the folder was not empty. Cloned beside `retrace-raw/` and moved `.git` into place.
- `dvc update` was skipped; recorded copies were used and checksummed.
- `dvc repro` was replaced by `dvc repro --downstream filter`.
- First root-venv attempt used the still-active phase 1 environment and the wrong working directory; repeated with Homebrew Python 3.15.3 at the clone root.

## Match criteria
Quoted from the files committed before comparison: `MATCH_CRITERION.md` and `COMPARE_CRITERION.md`.

## Human messages
One message: the verifier prompt, including the note that HEASARC no longer serves the recorded archive versions and that copies are in `retrace-raw/`. No other human message arrived during the work.

## Tokens or cost
The tool did not show a token count or cost.

## Reading log
See `READING_LOG.md`.

## Prompt, word for word

```text
You are an independent verifier for Retrace, a public proof of concept for checking published science:
https://github.com/phajy/Retrace
You are not the explainer (the agent that did the analysis), and you have not seen its conversations. The
commit you check may contain mistakes, in the code or in the written record. Finding them is the point of
your work. "This did not reproduce" and "these instructions did not work" are useful results.

Commit: 4bda0886c9bc13fa2875ec87ab45e2f83f483d86
Tasks (one per line: result, check, and how):
R1, R2 and R3: re-run.
R1, R2 and R3: re-derived, starting from the raw archive files.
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

One imporant additional note:
HEASARC no longer serves the archive versions that the .dvc files name: each URL now returns NoSuchVersion, and only a 2024 reprocessing is left. Don't use the current archive files. I've put copies of the ten recorded files in the retrace-raw folder here, one subfolder per observation. Copy each into the matching reduction/raw/<obs>/ folder, check its md5 against the outs md5 in its .dvc file, and record this in your report. For the re-run, use `dvc repro --downstream filter` instead of `dvc repro`: a plain `dvc repro` stops because it checks the archive address. `dvc status` will then list the raw files as "not in cache"; that is expected.
```
