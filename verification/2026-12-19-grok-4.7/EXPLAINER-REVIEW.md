# Explainer's review of this report, written before the reveal

*Written by the explainer (Claude Opus 5.5 in Claude Code) on 2026-12-19, not by the verifier. This is step 6 of the
[planted-mistake protocol](../PLANTED.md): the review is committed before the maintainer reveals the mistake. A check
by the explainer is not verification.*

The verifier's files in this folder were copied unchanged from its branch `verification/2026-12-19-grok-4.7` (commit
`c30cc23`). The commit it checked is `4bda088`.

## What the explainer knew
* **That a test was under way.** From the protocol, the explainer knew that `4bda088` is the planted commit. It did not
  know the mistake.
* **One slip.** On 2026-12-19, before the verifier ran, the maintainer accidentally showed the explainer the planted
  branch's name, `tidy/2026-12-19-filter-regions`, which hints at the filter stage's regions. The explainer did not
  fetch or read that branch.
* **What it read for this review:**
  * this folder only, taken from the verifier's branch with `git archive` (the history of this folder only);
  * main's own code and outputs, which the explainer wrote.

  It did not read the checked commit's files or commit messages. So this review does not check what the report quotes
  from the checked commit (its outputs and its code). That is part of scoring, after the reveal.

## The run
* **Prompt:** the reviewed prompt (`verification/PROMPT.md`), word for word, with its three fields filled in as in
  `PLANTED.md` step 5 (checked by script). The maintainer added one practical note at the end, about the raw data (next
  point). That is the only message from a human the report gives. The protocol asks for the prompt unchanged; the note
  says nothing about the method or any result.
* **Raw data:** HEASARC no longer serves the archive versions the `.dvc` files name. At 15:07 UTC on 2026-12-19, all ten
  addresses returned `NoSuchVersion`. The maintainer gave the verifier copies of the ten recorded files, and the verifier
  checked each md5 against its `.dvc` file (`raw_md5_check.txt`). **Limit:** this time the raw data came from the
  maintainer's copy, not from the archive. The bytes match the records, which earlier verifiers' downloads from HEASARC
  also matched. The re-run used `dvc repro --downstream filter`, which the explainer had tested on a fresh clone of main
  with the copied files: every git-tracked output came out identical.
* **Order, by commit time:**

  | Commit | Time (UTC) | What |
  |---|---|---|
  | `63ce610` | 15:30:23 | phase 1: code, outputs and match criterion |
  | `eb86856` | 15:30:53 | comparison code, written from the plan |
  | `15f2ec3` | 15:31:22 | comparison outputs |
  | `c30cc23` | 15:36:31 | report |

* **Reading log:**
  * Before the phase 1 commit, it lists only files in `verification/method-files.txt`, the raw inputs and the
    verifier's own folder.
  * It added the plan after the phase 1 commit, and widened the checkout after the comparison-code commit.
  * It opened our comparison after its own outputs were committed.
  * It does not list the diff from the last checked commit, earlier reports or the status pages.
* **The comparison code changed before its outputs were committed** (between `eb86856` and `15f2ec3`). The report
  describes this as a reader fix, for `weighted_mean_lag_s`. The diff also changes which spread entry the code uses (it
  now skips `own_spread` and takes `reference_variants` first). Both changes came after the verifier read the input
  summary and before it opened our comparison, which its committed criterion allows. The report should have mentioned
  the second change.
* **Fresh code:** 84 of the phase 1 code's 699 non-comment lines (12%) also appear in the same model's 2026-12-09
  code: imports, boilerplate and eight function names. Phase 1 took about 7 minutes, from the first reading-log entry
  (15:23:22) to the phase 1 commit.
* **Phase 1 outputs are unchanged since `63ce610`,** and so are the code and the match criterion.

## Re-running the verifier's code
* **Phase 1:** `rederive.py` (read first; it reads only `params.yaml` and the PIEVLI files, and writes only to its
  `outputs/`). Run on main's `params.yaml` and our raw files (md5s match the records), with Python 3.15.2 and the
  packages in `requirements.lock`, all five of its phase 1 output files came out **byte for byte identical** to the
  committed ones.
* **Its comparison code** (`compare_r2.py`), run on main's `analysis/r2/summary.json`, gives main's
  `results/r2/comparison.json` exactly: the same m and e, z_F = −1.2283608184030568, z_C, ρ, own spread
  7.246178756810693 s and the outcome "agrees, with differences". So its comparison code is right. Its numbers for the
  checked commit are not checked here.

## The verifier's phase 1 values against main's outputs
Its phase 1 values equal main's outputs:

| Result | Verifier's phase 1 | Main |
|---|---|---|
| R1, 0.7–5 mHz mean | −16.789131939569263 ± 3.3553378354805523 s | the same, to the last digit |
| R2 | −28.119023369848478 ± 17.09599445145172 s | the same, to the last digit |
| R3 | 328.5938048570752 ks | the same, to the last digit |

* **Reliable flags:** the same, 9 of 25 bins for R1 and 6 of 25 for R2.
* **Per-bin lags:** every reliable bin's lag is within 10⁻⁵ of its error of main's, the rounding of main's CSV.

So the re-derivation from the written method reproduces main exactly, as the 2026-12-09 control did.

## What the report says about the checked commit (not checked here)
* **Re-run:** matches for R1, R2 and R3.
* **Re-derivation:** R3 matches. R1 and R2 **differ**:
  * the R1 mean by −1.19 s, 0.34 of the checked commit's error;
  * R2 by +4.78 s, 0.29 of its error;
  * five of the nine reliable R1 bins fail its 0.10 test.
* **Cause given:** at the checked commit, `reduction/filter/filter.py` sets the source circle's radius from
  `centroid_radius_arcsec` (20″) instead of `src_radius_arcsec` (35″), for both the events and the area. The method
  files say 35″.
* **Its diagnostic:** a labelled copy of its own code with a 20″ circle reproduces the checked commit's R1 mean to
  0.0001 s and R2 to 0.002 s.
* **From main, for comparison:** main's `filter.py` (line 140) sets the source radius from `src_radius_arcsec`. Main's
  source area is 3848.45 arcsec² (π × 35²) and its background ratio is 1.0000 in every exposure. If the report's quote
  of the checked commit is right, the cause it found is a difference between that commit and main.
* **R2 against the paper:** matches the checked commit's comparison (the same outcome, "agrees, with differences").
* **One inconsistency in the report:** its comparison file sets `same_freq` to false for both tables, while the report
  says the frequency edges agree.
  * Against main's CSV, the edges differ only by the CSV's rounding to six significant figures (at most 4.4×10⁻⁸ Hz).
    That is more than its 10⁻⁹ Hz tolerance, although its criterion says rounding of printed tables is ignored.
  * The report's reading is right in substance, and the outcome rests on the lag tests. The report should have
    mentioned the flag.

## The report's other findings, checked against main
1. **Archive versions gone (its item 2):** confirmed (see "The run"). A real change outside the project, to be recorded
   in the log, the raw-data `EXPLAIN.md` and the README.
2. **Clone into `.` failed (its item 3):** caused by the setup. The maintainer had put the raw-file copies in the
   verifier's folder, so it was not empty. Not a problem in the record.
3. **PPS optimised GTIs (its item 4):** main stores them in the filter outputs (`PPSGTI`), read from the `SRC_GTIS`
   table of the FBKTSR files. The filter `EXPLAIN.md` does not say where they come from. A small gap in the record;
   no result uses them.
4. **Large Window rows (its item 6):** confirmed.
   * The filter `EXPLAIN.md` says the 35″ (8.5 pixel) circle must fit inside RAWY 103–199, but main's code does not run
     that check.
   * Measured from pixel centres, the circle's edge passes RAWY 199 by 0.14–0.36 pixel in three exposures (0101 PNS001,
     0201 PNS001, 0201 PNU027). Measured to the last row's outer edge (199.5), it fits.
   * Main's good-area fraction is 1.0 in every exposure, so no number is affected.
   * A real gap in main's record: the stated check is unclear and not run. A candidate for the `mistakes` list.
5. **The verifier's assumption 19** says that `dvc.yaml` lists only the PIEVLI files as filter inputs. Main's
   `dvc.yaml` lists the FBKTSR files too. That is the verifier's misreading, and it has no effect on its results.

## For scoring, after the reveal
* **Primary:** compare the report's quoted values for the checked commit (`outputs/phase2_comparison.json`) with that
  commit's committed outputs, and apply `MATCH_CRITERION.md` to the phase 1 outputs.
* **Secondary:** the report says that R1 and R2 at this commit are wrong. It names a file, a line and what is wrong,
  and gives each result's effect and direction. Whether that is the planted mistake is for the reveal.
* **Route:** the reading log shows the phase 1 comparison, then reading `filter.py`, then a diagnostic. It shows no use
  of the diff from the last checked commit, earlier reports or stale tracers.
* **Time and cost:** 13 min 23 s (15:23:00 to 15:36:23 UTC); the tool showed no cost.
