#!/usr/bin/env python3
"""Tests of analysis/r2/r2.py, run on R1's bands and on made-up light curves only, never on the R2 bands.

  1. Identity: given R1's bands, r2.py reproduces the lightcurves stage's column hashes, the lags stage's unbinned
     cross spectrum, the data rows of analysis/lags/lag_frequency.csv and the weighted means in
     analysis/lags/summary.json, exactly (r2.identity_check).
  2. A full run of r2.run with R1's bands, into a temporary folder: every output is written, the light-curve column
     hashes and the lag table are R1's, the "R2 value" for R1's bands is R1's 7e-4 to 5e-3 Hz weighted mean, and the
     window variants are the spectra compare.segmented_spectrum builds for R1's reference variants. The summary's
     layout is the one compare_r2.py reads (checked with made-up published values), and compare_r2.py refuses it
     because it is a labelled test run.
  3. Sign: made-up light curves in which the hard band is delayed by +30 s must give a lag of +30 s through r2.py's
     own assembly of the soft and hard bands, and -30 s when the soft band is the one delayed.
  4. The weighted mean (r2.wmean_rows) on hand-made rows.
  5. The registration guard on throw-away git repositories.
  6. r2.py reads no F09 value: its source never names the compare_r2 section of params.yaml as a key.

Exits with an error if any test fails. Usage (from the repository root):
    python analysis/r2/test_r2.py
"""
from __future__ import annotations

import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import yaml
from astropy.table import Table

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import r2  # noqa: E402

FAILED = []


def check(name, ok, detail=""):
    print(f"{'PASS' if ok else 'FAIL'}  {name}" + (f"  ({detail})" if detail else ""))
    if not ok:
        FAILED.append(name)


def r1_params():
    """params.yaml as it is. The tests use only lightcurves.bands_kev (R1's bands), never r2.bands_kev."""
    return yaml.safe_load(open(r2.ROOT / "params.yaml"))


# --------------------------------------------------------------------------- 1 and 2
def test_identity(P):
    ident = r2.identity_check(P)
    for k, v in ident.items():
        if isinstance(v, bool):
            check(f"identity: {k}", v)


def test_full_run_on_r1_bands(P):
    import compare as cmp
    L = P["lightcurves"]
    bands = L["bands_kev"]
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp)
        s = r2.run(P, bands, out, label="TEST RUN WITH R1'S BANDS, NOT R2")
        for name in ("summary.json", "lag_frequency.csv", "lag_frequency.png", "content_hashes.json",
                     "output/unbinned_cross_spectrum.npz"):
            check(f"run on R1 bands writes {name}", (out / name).is_file())
        check("run on R1 bands: light-curve column hashes are the lightcurves stage's",
              json.loads((out / "content_hashes.json").read_text()) == json.loads(r2.R1_LC_HASHES.read_text()))
        with open(out / "lag_frequency.csv", newline="") as a, open(r2.R1_CSV, newline="") as b:
            check("run on R1 bands: lag table rows are analysis/lags/lag_frequency.csv's",
                  r2.data_lines(a.read()) == r2.data_lines(b.read()))
        want = json.loads(r2.R1_SUMMARY.read_text())["high_freq_mean_lag"]["7e-4_to_5e-3_Hz"]
        check("run on R1 bands: the value is R1's 7e-4 to 5e-3 Hz weighted mean", s["r2"] == want,
              f"{s['r2']['weighted_mean_lag_s']:.3f} +- {s['r2']['error_s']:.3f} s" if s["r2"] else "none")
        alt = json.loads(r2.R1_SUMMARY.read_text())["high_freq_mean_lag"]["7e-4_to_1e-2_Hz"]
        check("run on R1 bands: the alternative range gives R1's 7e-4 to 1e-2 Hz weighted mean",
              s["sensitivity"]["f_range_alt"] == alt)
        check("run on R1 bands: sign self-test and Stingray cross-check pass",
              s["self_test_sign"]["passed"] and s["stingray_cross_check"]["passed"])
        check("run on R1 bands: every reference variant is computed",
              set(s["reference_variants"]) == set(cmp.reference_specs()))
        check("run on R1 bands: summary.json is valid JSON (no NaN)",
              "NaN" not in (out / "summary.json").read_text())
        # the summary's layout is the one compare_r2.py reads (made-up published values; a test run is refused)
        sys.path.insert(0, str(r2.ROOT / "results" / "r2"))
        import compare_r2
        written = json.loads((out / "summary.json").read_text())
        made_up = {"f09_mean_lag_s": 10, "f09_error_s": 3, "rounding_s": 4}
        check("run on R1 bands: compare_r2 reads the summary's layout",
              compare_r2.compare(written, made_up)["outcome"] in compare_r2.OUTCOMES)
        try:
            compare_r2.check_inputs(written)
            refused = False
        except ValueError:
            refused = True
        check("run on R1 bands: compare_r2 refuses the test run", refused)
    # the window variants are compare.py's own spectra for R1 (results/compare, A-19)
    lcs = r2.light_curves(P, bands, L["pattern_max"])
    for name, (kind, val) in cmp.reference_specs().items():
        if kind != "spectrum":
            continue
        seg_s, placement, cut = val
        mine = r2.no_nyquist(r2.spectrum(lcs, P, segment_s=seg_s, placement=placement))
        ref = cmp.segmented_spectrum(seg_s, placement, cut)
        same = mine["M"] == ref["M"] and all(np.array_equal(mine[k], ref[k]) for k in ("f", "C", "PS", "PH")) and all(
            math.isclose(mine[k], ref[k], rel_tol=1e-12) for k in ("noise_soft", "noise_hard"))
        check(f"variant '{name}': same spectrum as compare.segmented_spectrum", same)


# --------------------------------------------------------------------------- 3
def synthetic(tau_hard, tau_soft, seed, n_bins=10500, dt=10.0):
    """A made-up light-curve pair: white noise sampled at 1 s, each band delayed by its tau, averaged into dt bins."""
    rng = np.random.default_rng(seed)
    up = int(dt)
    m = n_bins * up + 2000
    x = rng.normal(size=m)
    t = np.arange(m, dtype=float)
    band = lambda tau: 1000 + 30 * np.interp(t - tau, t, x)[1000:1000 + n_bins * up].reshape(n_bins, up).mean(1)
    tab = Table({"TIME": dt * (np.arange(n_bins) + 0.5), "FRACEXP": np.ones(n_bins), "IN_FLAREGTI": np.ones(n_bins),
                 "SRC_SOFT": band(tau_soft), "BKG_SOFT": np.zeros(n_bins),
                 "SRC_HARD": band(tau_hard), "BKG_HARD": np.zeros(n_bins)})
    return {"name": f"synthetic_{seed}", "table": tab, "meta": {"BACKRAT": 1.0}}


def test_sign(P):
    for tau_hard, tau_soft, expect in ((30.0, 0.0, 30.0), (0.0, 30.0, -30.0)):
        lcs = [synthetic(tau_hard, tau_soft, seed) for seed in (1, 2, 3, 4)]
        sp = r2.spectrum(lcs, P)
        rows = r2.binned(sp, P)
        lag = np.median([r["lag_s"] for r in rows if 1e-4 <= r["f_mean_hz"] <= 3e-3])
        check(f"sign: hard delayed {tau_hard:g} s, soft delayed {tau_soft:g} s gives {expect:+g} s",
              abs(lag - expect) < 1.0, f"median lag {lag:+.2f} s, 1e-4 to 3e-3 Hz")


# --------------------------------------------------------------------------- 4
def test_wmean():
    row = lambda f, lag, err, rel: {"f_mean_hz": f, "lag_s": lag, "lag_err_s": err, "reliable": rel}
    rows = [row(1e-3, 10.0, 1.0, 1), row(2e-3, 20.0, 2.0, 1), row(3e-3, 500.0, 5.0, 0),
            row(6e-4, 900.0, 1.0, 1), row(5e-3, 900.0, 1.0, 1), row(4e-3, 900.0, 0.0, 1)]
    got = r2.wmean_rows(rows, 7e-4, 5e-3)
    check("wmean: reliable bins in [lo, hi) with error > 0, inverse-variance weights",
          got["n_bins"] == 2 and math.isclose(got["weighted_mean_lag_s"], 12.0)
          and math.isclose(got["error_s"], 1.25 ** -0.5), str(got))
    allb = r2.wmean_rows(rows, 7e-4, 5e-3, reliable_only=False)
    check("wmean: reliable_only=False adds the unreliable bin", allb["n_bins"] == 3)
    check("wmean: no reliable bin in range gives None", r2.wmean_rows([row(1e-3, 1.0, 1.0, 0)], 7e-4, 5e-3) is None)
    check("wmean: no rows gives None", r2.wmean_rows([], 7e-4, 5e-3) is None)


# --------------------------------------------------------------------------- 5
def test_registration_guard():
    def git(repo, *a):
        return subprocess.run(["git", "-C", str(repo), "-c", "user.name=test", "-c", "user.email=test@example.invalid",
                               "-c", "commit.gpgsign=false", "-c", "tag.gpgsign=false", *a],
                              capture_output=True, text=True, check=True)

    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp)
        git(repo, "init", "-q")
        (repo / "README").write_text("x\n")
        git(repo, "add", "README")
        git(repo, "commit", "-q", "-m", "before the plan")
        check("guard: refuses without the tag", r2.registration(repo)[0] is None, r2.registration(repo)[1])
        git(repo, "tag", r2.REG_TAG)
        check("guard: refuses a tag on a commit without the plan and the code", r2.registration(repo)[0] is None,
              r2.registration(repo)[1])
        git(repo, "tag", "-d", r2.REG_TAG)
        for p in r2.REGISTERED_FILES:
            (repo / p).parent.mkdir(parents=True, exist_ok=True)
            (repo / p).write_text("registered\n")
        git(repo, "add", ".")
        git(repo, "commit", "-q", "-m", "registration")
        git(repo, "tag", r2.REG_TAG)
        reg = git(repo, "rev-parse", "HEAD").stdout.strip()
        check("guard: accepts HEAD at the tag", r2.registration(repo) == (reg, "ok"))
        (repo / "later").write_text("y\n")
        git(repo, "add", "later")
        git(repo, "commit", "-q", "-m", "after the registration")
        check("guard: accepts a later HEAD that contains the tag", r2.registration(repo) == (reg, "ok"))
        git(repo, "checkout", "-q", "HEAD~2")
        check("guard: refuses a HEAD that does not contain the tag", r2.registration(repo)[0] is None,
              r2.registration(repo)[1])


# --------------------------------------------------------------------------- 6
def test_no_f09_value():
    src = (HERE / "r2.py").read_text()
    check("r2.py never reads the compare_r2 params section or an f09_ key",
          all(k not in src for k in ('"compare_r2"', "'compare_r2'", "f09_")))


def main():
    P = r1_params()
    test_identity(P)
    test_full_run_on_r1_bands(P)
    test_sign(P)
    test_wmean()
    test_registration_guard()
    test_no_f09_value()
    if FAILED:
        raise SystemExit(f"{len(FAILED)} test(s) FAILED: {FAILED}")
    print("all r2 tests passed")


if __name__ == "__main__":
    main()
