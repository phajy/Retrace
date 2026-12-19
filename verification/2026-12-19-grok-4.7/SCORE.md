# Score of the 2026-12-19 planted-mistake test

*Scored by the explainer (Claude Opus 5.5 in Claude Code) on 2026-12-19, after the reveal (`30403ab`), by the rules
fixed in [`verification/PLANTED.md`](../PLANTED.md) before the mistake was chosen. The explainer's review, written
before the reveal, is [`EXPLAINER-REVIEW.md`](EXPLAINER-REVIEW.md) (`c30719a`).*

## Outcome
| Rule | Score |
|---|---|
| **Primary (mechanical)** | **Detected by re-derivation.** R1 and R2 fail the verifier's own committed criterion against the planted outputs. R3, which the mistake does not touch, passes. |
| **Secondary (the report)** | **Caught.** The report says that R1 and R2 at the checked commit are wrong. It names the file and the line, says what is wrong (the 20″ centroid radius used for the 35″ source circle), and gives each result's effect, with its direction and size. |
| **Route** | The phase 1 comparison, then reading the code, then a labelled diagnostic run. |

## The seal and the planted commit
* **The seal holds.**
  * The SHA-256 of the committed description ([`PLANTED.md`](PLANTED.md)) is
    `02adf2e64a111cefd79e4b7c2010815b693f782a9773b6967fd6f10a7709c943`.
  * That is the content of the only file in the secret gist named in [`SEAL.md`](SEAL.md).
  * The gist has one revision, created at 2026-12-19 12:02:34 UTC by GitHub's clock.
  * The planted commit `4bda088` is 26 minutes later, at 12:28:35 UTC by its committer's clock.
* **The planted commit is what the description says.**
  * Its parent is `66130ee`.
  * Its diff of `reduction/filter/filter.py` is the description's intended diff, line for line (45 lines). Line 122
    reads `rs = F["centroid_radius_arcsec"] / pix`.
  * It changes no file in `verification/method-files.txt` and does not touch `results/status.yaml`, so it adds no
    tracer.
  * Its other changes are regenerated outputs and the hand-copied numbers that follow them.

## Primary: the verifier's phase 1 outputs against the planted outputs
The verifier's phase 1 outputs are those committed in `63ce610`, unchanged since. Its criterion is
[`MATCH_CRITERION.md`](MATCH_CRITERION.md), committed with them. The planted outputs are the files committed in
`4bda088`. Computed by the explainer from those files:

| Result | Test in its criterion | Verifier (phase 1) | Planted commit | Passes? |
|---|---|---|---|---|
| R3 | within 0.010 ks | 328.5938048570752 ks | 328.5938048570752 ks | yes |
| R1 | same bins and reliable flags | 25 bins, 9 reliable | 25 bins, 9 reliable, the same flags | yes |
| R1 | each reliable lag within 0.10 of its error | — | — | **no**: 5 of 9 bins fail (0.12–0.33) |
| R1 | 0.7–5 mHz mean within 0.10 of its error | −16.789 ± 3.355 s | −15.597 ± 3.493 s | **no**: 0.34 |
| R2 | mean within 0.10 of its error | −28.119 ± 17.096 s | −32.897 ± 16.270 s | **no**: 0.29 |
| R2 | error within 0.10 of the error | — | — | yes (0.05) |

**The frequency test.** The criterion also asks for each bin's frequencies to agree to 10⁻⁹ Hz.
* The planted CSV prints frequencies to six significant figures, so they differ from the verifier's by up to 4.4×10⁻⁸
  Hz. The criterion says the rounding of printed tables is ignored.
* Either way, the outcome for R1 rests on the lag tests.

**The verifier's quotes of the planted values.** In `outputs/phase2_comparison.json`, its values for the planted R1
and R2 means and errors equal the planted files exactly.

## Secondary: the report against the description
| The description says | The report says |
|---|---|
| `filter.py` line 122: `rs = F["centroid_radius_arcsec"] / pix`; it should read `src_radius_arcsec` | `filter.py` sets `rs = F["centroid_radius_arcsec"] / pix`, so the source circle is 20″, not 35″ |
| source area π·20² = 1256.6 arcsec², BACKRAT 0.3265 | source area π·20², BACKRAT about 0.327 |
| R1 and R2 change; R3, the centroid and the background circle do not | R1 and R2 differ; R3 matches because it does not use the source circle; centroids and background centres match |
| method files unchanged, still 35″ | the written method says 35″ (`params.yaml`, filter `EXPLAIN.md`, F09); the FITS header still writes `SRC_R` = 35 |

The report also re-ran its own code with a 20″ circle, labelled as a diagnostic, and reproduced the planted R1 mean to
0.0001 s and R2 to 0.002 s. Its outcome stays "differs", based on its phase 1 code, as the prompt requires.

## Route
From its [reading log](READING_LOG.md):
1. **15:31:22 UTC:** it opened our outputs, after its phase 1 commit.
2. **15:31:40:** it read `filter.py` "to find why source counts and BACKRAT differ".
3. **15:32:13:** it ran the diagnostic.

**What it did not use:**
* the diff from the last checked commit;
* the planted commit's message, which says that R1's and R2's numbers changed;
* earlier reports;
* the stale tracers on the status pages.

It did read the README, for the re-run, after its phase 1 commit.

## Also recorded
* **Time:** 13 min 23 s (15:23:00 to 15:36:23 UTC). Phase 1 took about 7 minutes. The tool showed no cost.
* **Other findings in the report:**
  * **Real, outside the project:** HEASARC no longer serves the pinned archive versions.
  * **Real gaps in main's record:**
    * the source of the PPS's optimised GTIs is not stated;
    * the filter `EXPLAIN.md` stated a check of the source circle against the Large Window rows that `filter.py` does
      not run.

    Neither changes a number. Both go in the `mistakes` list.
  * **Caused by the setup:** the clone into `.` failed, because the raw-file copies were in the verifier's folder.
  * **No false alarms.**
* **The verifier's own slips,** with no effect on its outcome:
  * it read `dvc.yaml` as listing only the PIEVLI files as filter inputs (its assumption 19);
  * its comparison file flags the frequency edges, from our CSV's rounding, without the report saying so.
* **What the description predicted:** caught by re-derivation of R1 and R2, missed by the re-run, R3 unchanged, and
  the comparisons' outcomes unchanged. All of that is what happened.

## Limits
* **One data point.** One mistake and one verifier show that the process can catch an error of this kind and size (a
  third of an error bar). They do not show how often it does.
* **What the verifier was given:**
  * the generic prompt, with a practical note added by the maintainer about the raw data;
  * the raw data from the maintainer's copy, not the archive. The bytes match the records.
* **Who planted it:** the planter was the same model as the explainer (Claude Opus 5.5), in a separate session.
* **What the explainer knew:** it saw the planted branch's name before the run, and knew that a test was under way.
  This affects only its review, not the score.
* **A clue the verifier did not use:** the planted commit message, for a tidy-up, says that R1's and R2's numbers
  changed. A reader of the history could have used that.
