# Stage compare_r2 — R2 against F09's −6 ± 18 s

Script: `compare_r2.py` (tests: `test_compare_r2.py`, run first by the stage) · parameters: `compare_r2` · plan:
[`PLAN.md`](PLAN.md) · input: [`analysis/r2/summary.json`](../../analysis/r2/EXPLAIN.md) · output:
`comparison.json`, whose `outcome` key the status page reads.

## Status
Written by the explainer (Claude Opus 5.5 in Claude Code) on 2026-12-09, with the code and before R2 was computed
([`PLAN.md`](PLAN.md), step 2). It holds no R2 number and no outcome.

## What it does
It applies the rule in [`PLAN.md`](PLAN.md) ("Comparison rule"), with m ± e our R2, T = −6 s and S = 18 s F09's
number, and δ = 0.5 s its rounding (A-23, A-24):
* z_F = (m − T)/√(S² + δ²), the main statistic. Our error is not added, because both analyses use the same photons.
* z_C = (m − T)/√(e² + S² + δ²), reported only.
* ρ = e/S. The errors count as similar if 0.67 ≤ ρ ≤ 1.5.
* **Outcome:**
  * "agrees" if |z_F| ≤ 1;
  * "agrees, with differences" if 1 < |z_F| ≤ 2, with `within_own_spread` saying whether |m − T| is at most our own
    spread;
  * "does not agree" if |z_F| > 2;
  * "not covered by the plan" if `analysis/r2/summary.json` has no R2, because no reliable bin lies in the range.
* **Reported alongside, never replacing the outcome:**
  * z_F with the sign of F09's number reversed (T = +6 s, A-23), and the outcome that would give;
  * z_F for each sensitivity value and each reference variant.
* **Reported as a fact, not checked:** |m|/e, whether our R2 is consistent with zero. F09's reading of its number,
  that iron-L and iron-K vary together, is not part of R2.

F09's numbers are in the `compare_r2` section of `params.yaml`, read by this stage only. The thresholds are constants
in `compare_r2.py`, fixed with the plan.

**It refuses** a summary that is a labelled test run, records no registration commit, or whose identity check, sign
self-test or Stingray cross-check did not pass.

## Checks
`test_compare_r2.py` uses made-up values only. The made-up "published" number is T = 10 s, S = 3 s, δ = 4 s, so
√(S² + δ²) = 5 s and the boundaries fall on exact numbers. It checks:
* each outcome, including both boundaries |z_F| = 1 and 2, and "not covered by the plan";
* z_C and ρ, and the ρ thresholds;
* the fact |m|/e;
* `within_own_spread`;
* the reversed sign, which must not change the outcome;
* the different shapes of the sensitivity entries;
* the refusals;
* that the outcome words are the status page's `COMPARISON_OUTCOMES`.

Run by the explainer on 2026-12-09: 31 checks, all passed. `analysis/r2/test_r2.py` also checks that a summary written
by `r2.py` (a test run with R1's bands) has the layout this stage reads.
