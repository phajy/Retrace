#!/usr/bin/env python3
"""Tests of compare_r2.py on MADE-UP values. No value from F09, and nothing derived from one, is used.

The made-up "published" number is T = 10 s with S = 3 s and a rounding term delta = 4 s, so that sqrt(S^2 + delta^2)
is exactly 5 s and the boundaries |z_F| = 1 and 2 fall on exact numbers. Made-up summaries in the layout of
analysis/r2/summary.json then check each outcome, the boundaries, z_C, rho, our own spread, the values reported
alongside, and that test runs and failed runs are refused.

Exits with an error if any test fails. Usage (from the repository root):
    python results/r2/test_compare_r2.py
"""
from __future__ import annotations

import ast
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import compare_r2 as c  # noqa: E402

MADE_UP = {"f09_mean_lag_s": 10, "f09_error_s": 3, "rounding_s": 4}   # made up: sqrt(3^2 + 4^2) = 5
FAILED = []


def check(name, ok, detail=""):
    print(f"{'PASS' if ok else 'FAIL'}  {name}" + (f"  ({detail})" if detail else ""))
    if not ok:
        FAILED.append(name)


def wm(m, e, n=3):
    return {"f_range_hz": [7e-4, 5e-3], "n_bins": n, "weighted_mean_lag_s": m, "error_s": e}


def summary(m, e=3.0, spread=6.0, variants=None, sensitivity=None):
    """A made-up summary in the layout r2.py writes."""
    return {"label": None, "registration": {"tag": "r2-registered", "commit": "0" * 40},
            "identity_check": {"passed": True}, "self_test_sign": {"passed": True},
            "stingray_cross_check": {"passed": True},
            "r2": None if m is None else wm(m, e),
            "own_spread": {"value_s": spread, "from": "made-up variant"},
            "reference_variants": variants if variants is not None else {"made-up variant": wm(16.0, 4.0)},
            "sensitivity": sensitivity if sensitivity is not None else {
                "f_range_alt": wm(12.0, 2.0), "all_bins_reliable_or_not": None,
                "one_broad_bin": {"f_mean_hz": 2e-3, "lag_s": 0.0, "lag_err_s": 5.0, "reliable": 1},
                "pattern_max_12": {"pattern_max": 12, "n_segments": 4, "value": wm(20.0, 2.0)},
                "background_subtract_false": {"background_subtract": False, "n_segments": 4, "value": None}}}


def test_outcomes():
    cases = [(10.0, 0.0, "agrees"), (15.0, 1.0, "agrees"), (5.0, -1.0, "agrees"),
             (15.5, 1.1, "agrees, with differences"), (20.0, 2.0, "agrees, with differences"),
             (0.0, -2.0, "agrees, with differences"), (20.5, 2.1, "does not agree"),
             (-10.0, -4.0, "does not agree")]
    for m, z, want in cases:
        out = c.compare(summary(m), MADE_UP)
        check(f"m = {m:g}: z_F = {z:+g}, outcome '{want}'",
              math.isclose(out["z_F"], z, abs_tol=1e-12) and out["outcome"] == want,
              f"z_F {out['z_F']:+.12g}, outcome {out['outcome']}")
    out = c.compare(summary(None), MADE_UP)
    check("no reliable bin in range: 'not covered by the plan', no z", out["outcome"] == "not covered by the plan"
          and out["z_F"] is None and out["within_own_spread"] is None)
    check("no reliable bin in range: values alongside still reported",
          out["alongside_never_replacing_the_outcome"]["sensitivity"]["f_range_alt"]["z_F"] == (12.0 - 10.0) / 5)


def test_other_numbers():
    out = c.compare(summary(14.0, e=0.0), MADE_UP)
    check("z_C equals z_F when our error is zero", math.isclose(out["z_C"], out["z_F"]))
    out = c.compare(summary(14.0, e=math.sqrt(11.0)), MADE_UP)
    check("z_C = (m - T) / sqrt(e^2 + S^2 + delta^2)", math.isclose(out["z_C"], 4.0 / 6.0))
    check("rho = e / S", math.isclose(out["rho"], math.sqrt(11.0) / 3.0))
    for e, want in ((3 * 0.67, True), (3 * 1.5, True), (3 * 0.66, False), (3 * 1.51, False)):
        check(f"rho = {e / 3:.2f}: similar is {want}", c.compare(summary(14.0, e=e), MADE_UP)["rho_similar"] is want)
    check("fact |m| / e reported", math.isclose(c.compare(summary(-12.0, e=4.0), MADE_UP)
                                                ["fact_not_checked"]["abs_m_over_e"], 3.0))


def test_spread_and_alongside():
    check("|m - T| = 8 > spread 6: not within our own spread",
          c.compare(summary(18.0, spread=6.0), MADE_UP)["within_own_spread"] is False)
    check("|m - T| = 8 <= spread 8: within our own spread",
          c.compare(summary(18.0, spread=8.0), MADE_UP)["within_own_spread"] is True)
    check("no spread (no variant with a value): within is None",
          c.compare(summary(18.0, spread=None), MADE_UP)["within_own_spread"] is None)
    out = c.compare(summary(-10.0), MADE_UP)
    rev = out["alongside_never_replacing_the_outcome"]["sensitivity"]["sign_of_F09_value_reversed"]
    check("sign of F09's value reversed: T = -10 gives z_F = 0, reported without changing the outcome",
          rev["T_s"] == -10.0 and math.isclose(rev["z_F"], 0.0) and rev["outcome_would_be"] == "agrees"
          and out["outcome"] == "does not agree")
    s = out["alongside_never_replacing_the_outcome"]["sensitivity"]
    check("sensitivity values: each shape read, missing ones None",
          math.isclose(s["one_broad_bin"]["z_F"], -2.0) and math.isclose(s["pattern_max_12"]["z_F"], 2.0)
          and s["background_subtract_false"] is None and s["all_bins_reliable_or_not"] is None)
    v = out["alongside_never_replacing_the_outcome"]["reference_variants"]["made-up variant"]
    check("reference variants: z_F reported", math.isclose(v["z_F"], 1.2))


def test_refusals():
    ok = summary(10.0)
    c.check_inputs(ok)
    check("a registered run whose checks passed is accepted", True)
    for name, change in (("a labelled test run", {"label": "TEST RUN"}),
                         ("a run without a registration commit", {"registration": {"tag": "r2-registered",
                                                                                   "commit": None}}),
                         ("a failed identity check", {"identity_check": {"passed": False}}),
                         ("a failed sign self-test", {"self_test_sign": {"passed": False}}),
                         ("a failed Stingray cross-check", {"stingray_cross_check": {"passed": False}})):
        try:
            c.check_inputs({**ok, **change})
            refused = False
        except ValueError:
            refused = True
        check(f"refuses {name}", refused)


def test_outcome_words():
    tree = ast.parse((c.ROOT / "tools" / "status_page.py").read_text())
    words = next(ast.literal_eval(n.value) for n in tree.body if isinstance(n, ast.Assign)
                 and any(getattr(t, "id", None) == "COMPARISON_OUTCOMES" for t in n.targets))
    check("the outcome words are the status page's COMPARISON_OUTCOMES", tuple(c.OUTCOMES) == tuple(words))


def main():
    test_outcomes()
    test_other_numbers()
    test_spread_and_alongside()
    test_refusals()
    test_outcome_words()
    if FAILED:
        raise SystemExit(f"{len(FAILED)} test(s) FAILED: {FAILED}")
    print("all compare_r2 tests passed")


if __name__ == "__main__":
    main()
