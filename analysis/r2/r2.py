#!/usr/bin/env python3
"""Stage r2: R2, the mean lag between 0.5-1 keV and 3-7 keV above 7e-4 Hz, as registered in results/r2/PLAN.md.

R2 is R1's method with only the two bands changed (A-21). The code that made R1 is imported, not copied:
  * lightcurves.overlap (exposure fractions), and the binning loop of lightcurves.main, followed step by step;
  * lags.choose_segments, lags.fill_gaps, lags.averaged_spectra, lags.bin_spectra, lags.self_test and
    lags.stingray_check, with the segment loop of lags.main followed step by step;
  * compare.per_bin, compare.shift_edges, compare.usable_mask and compare.reference_specs for the reference variants
    of our own analysis (A-19), so that R2's variants are exactly R1's.
The two loops that lags.main and lightcurves.main hold inline are the only code written again here. The identity check
(step 1) shows that, given R1's bands, this code reproduces R1 exactly, so the only difference between R1 and R2 is the
bands.

SIGN CONVENTION (as R1 and F09 Fig. 3): lag > 0 means the HARD band (3-7 keV) lags the SOFT band (0.5-1 keV).

Steps:
  0. Registration guard: refuses to run unless the git tag r2-registered exists, points at a commit that holds the plan
     and this code, and is an ancestor of HEAD (PLAN.md, step 3). This stops R2 being computed by accident before the
     plan, the code and the tests are fixed. It is a safeguard against accidents, not proof of the order: that rests on
     GitHub's timestamps (PLAN.md, step 3).
  1. Identity check: given R1's bands (params.yaml, lightcurves.bands_kev), the same code must reproduce the column
     hashes of the lightcurves stage, the lags stage's unbinned cross spectrum, the data rows of
     analysis/lags/lag_frequency.csv, and the weighted means in analysis/lags/summary.json, all exactly.
  2. Light curves in the R2 bands (params.yaml, r2.bands_kev) from the filtered event lists, with the lightcurves
     stage's selection; written to output/ with their column hashes in content_hashes.json.
  3. Cross spectrum, binned lags, coherence and errors exactly as for R1; lags.self_test and lags.stingray_check.
  4. R2 (A-22): the inverse-variance weighted mean of the reliable binned lags with frequency in r2.f_range_hz.
  5. The reference variants (A-19) and our own spread; the sensitivity values listed in PLAN.md.

It reads no value from F09: those are read only by results/r2/compare_r2.py.

Usage:  python analysis/r2/r2.py   (normally via `dvc repro r2`, which runs analysis/r2/test_r2.py first)
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import yaml
from astropy.io import fits
from astropy.table import Table

ROOT = Path(__file__).resolve().parents[2]
for _p in (ROOT, ROOT / "analysis" / "lags", ROOT / "analysis" / "lightcurves", ROOT / "results" / "compare"):
    sys.path.insert(0, str(_p))
import lags  # noqa: E402  the lags stage: its functions made R1
import lightcurves  # noqa: E402  the lightcurves stage (overlap)
import compare as cmp  # noqa: E402  R1's comparison: the reference variants (A-19)
from tools.fits_hashes import file_hashes  # noqa: E402

import matplotlib.pyplot as plt  # noqa: E402  (lags and lightcurves have already selected the Agg backend)

FILT = ROOT / "reduction" / "filter" / "output"
HERE = ROOT / "analysis" / "r2"
PLAN = ROOT / "results" / "r2" / "PLAN.md"
REG_TAG = "r2-registered"
REGISTERED_FILES = ("results/r2/PLAN.md", "analysis/r2/r2.py")

# R1's outputs, used only by the identity check (step 1)
R1_LC_HASHES = ROOT / "analysis" / "lightcurves" / "content_hashes.json"
R1_NPZ = ROOT / "analysis" / "lags" / "output" / "unbinned_cross_spectrum.npz"
R1_CSV = ROOT / "analysis" / "lags" / "lag_frequency.csv"
R1_SUMMARY = ROOT / "analysis" / "lags" / "summary.json"


def md5(path: Path) -> str:
    return hashlib.md5(path.read_bytes()).hexdigest()


def kev(lo_hi) -> str:
    return f"{lo_hi[0]:g}-{lo_hi[1]:g} keV"


# --------------------------------------------------------------------------- step 0: registration guard
def registration(repo: Path = ROOT):
    """(commit, "ok") if the tag REG_TAG exists, its commit holds REGISTERED_FILES and HEAD contains it;
    otherwise (None, reason)."""
    def git(*args):
        return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True)

    r = git("rev-parse", "--verify", "--quiet", f"refs/tags/{REG_TAG}^{{commit}}")
    if r.returncode != 0:
        return None, f"there is no git tag {REG_TAG}"
    commit = r.stdout.strip()
    missing = [p for p in REGISTERED_FILES if git("cat-file", "-e", f"{commit}:{p}").returncode != 0]
    if missing:
        return None, f"the commit tagged {REG_TAG} ({commit[:7]}) does not hold {', '.join(missing)}"
    if git("merge-base", "--is-ancestor", commit, "HEAD").returncode != 0:
        return None, f"the commit tagged {REG_TAG} ({commit[:7]}) is not an ancestor of HEAD"
    return commit, "ok"


# --------------------------------------------------------------------------- step 2: light curves
_EVENTS = {}


def events(P):
    """Filtered events and GTIs of each included exposure (read once)."""
    key = tuple((e["obsid"], e["expo"]) for e in P["exposures"] if e["include"])
    if key not in _EVENTS:
        out = []
        for obsid, expo in key:
            name = f"{obsid}_{expo}"
            with fits.open(FILT / f"{name}_filtered.fits") as h:
                out.append({"name": name, "meta": dict(h[0].header),
                            "src": Table.read(h["SRC_EVENTS"]), "bkg": Table.read(h["BKG_EVENTS"]),
                            "std": np.column_stack([h["STDGTI"].data["START"], h["STDGTI"].data["STOP"]]),
                            "fgti": np.column_stack([h["FLAREGTI"].data["START"], h["FLAREGTI"].data["STOP"]])})
        _EVENTS[key] = out
    return _EVENTS[key]


def light_curves(P, bands, pattern_max):
    """In-memory light curves following lightcurves.main step by step: a regular grid of dt_s bins over the standard
    GTIs; FRACEXP and IN_FLAREGTI from lightcurves.overlap; raw counts SRC_<BAND>, BKG_<BAND> of events with
    PATTERN <= pattern_max and PI in [lo, hi) eV (A-06, A-07)."""
    dt = float(P["lightcurves"]["dt_s"])
    out = []
    for ev in events(P):
        std = ev["std"]
        t0, t1 = std[:, 0].min(), std[:, 1].max()
        nb = int(np.floor((t1 - t0) / dt))
        edges = t0 + dt * np.arange(nb + 1)
        cols = {"TIME": 0.5 * (edges[:-1] + edges[1:]),
                "FRACEXP": lightcurves.overlap(edges, std),
                "IN_FLAREGTI": lightcurves.overlap(edges, ev["fgti"])}
        counts = {}
        for band, (lo, hi) in bands.items():
            lo_ev, hi_ev = 1000 * lo, 1000 * hi
            for reg, e in (("SRC", ev["src"]), ("BKG", ev["bkg"])):
                sel = (e["PATTERN"] <= pattern_max) & (e["PI"] >= lo_ev) & (e["PI"] < hi_ev)
                c, _ = np.histogram(np.asarray(e["TIME"][sel]), bins=edges)
                cols[f"{reg}_{band.upper()}"] = c.astype(np.int32)
                counts[f"{reg}_{band}"] = int(c.sum())
        out.append({"name": ev["name"], "table": Table(cols), "meta": ev["meta"], "counts": counts,
                    "pattern_max": pattern_max, "bands": bands, "dt": dt})
    return out


def write_light_curve(path: Path, lc):
    """FITS file laid out as the lightcurves stage's (same columns and header keywords)."""
    hdu = fits.table_to_hdu(lc["table"])
    hdu.name = "LIGHTCURVE"
    for k in ("OBS_ID", "EXPO", "BACKRAT", "SRCAREA", "BKGAREA", "MJDREF", "TIMESYS"):
        hdu.header[k] = lc["meta"][k]
    hdu.header["DT"] = (lc["dt"], "bin size (s)")
    hdu.header["PATMAX"] = (lc["pattern_max"], "PATTERN <= PATMAX")
    for band, (lo, hi) in lc["bands"].items():
        hdu.header[f"E_{band.upper()[:4]}"] = f"{lo}-{hi} keV (PI in [lo, hi) eV)"
    hdu.header["COMMENT"] = "Retrace analysis/r2/r2.py; counts NOT background-subtracted"
    fits.HDUList([fits.PrimaryHDU(), hdu]).writeto(path, overwrite=True)


# --------------------------------------------------------------------------- step 3: spectra
def spectrum(lcs, P, segment_s=None, placement="lags", background_subtract=None):
    """Segment-averaged cross spectrum following lags.main step by step (A-08 to A-10). Returns the full Fourier
    grid (Nyquist frequency included, as lags.main passes it to lags.bin_spectra), the noise levels, the segments
    and segment information, or None if no segment was found.
    segment_s: another window length (reference variants); placement="end": the window moved to the end of the usable
    stretch that holds the window lags.choose_segments picks (as compare.segmented_spectrum); background_subtract:
    overrides lags.background_subtract (sensitivity)."""
    L, A = P["lightcurves"], dict(P["lags"])
    if segment_s is not None:
        A["segment_s"] = segment_s
    if background_subtract is not None:
        A["background_subtract"] = background_subtract
    dt = float(L["dt_s"])
    n = int(round(A["segment_s"] / dt))
    soft_segs, hard_segs, seginfo = [], [], []
    noise_s = noise_h = 0.0
    for lc in lcs:
        tab, name = lc["table"], lc["name"]
        r = float(lc["meta"]["BACKRAT"])
        segs, notes = lags.choose_segments(tab, L, A, dt)
        full = np.asarray(tab["FRACEXP"]) >= 1.0
        if placement == "end" and segs:
            (i0, _), = segs
            a, b = next((a, b) for a, b in lags.runs(cmp.usable_mask(tab, A, dt)) if a <= i0 < b)
            segs = [(b - n, b)]
            notes = {"placement": "end of the usable stretch", "bins_interpolated": int(np.sum(~full[b - n:b]))}
        for i0, i1 in segs:
            g = full[i0:i1]
            out = {}
            for band in ("SOFT", "HARD"):
                src = np.asarray(tab[f"SRC_{band}"][i0:i1], float)
                bkg = np.asarray(tab[f"BKG_{band}"][i0:i1], float)
                net = src - r * bkg if A["background_subtract"] else src
                var = src + (r ** 2 * bkg if A["background_subtract"] else 0.0)
                out[band] = (lags.fill_gaps(net, g) if not g.all() else net, var[g].sum() / g.sum() * g.size)
            soft_segs.append(out["SOFT"][0])
            hard_segs.append(out["HARD"][0])
            noise_s += out["SOFT"][1]
            noise_h += out["HARD"][1]
            seginfo.append({"exposure": name, "tstart": float(tab["TIME"][i0] - dt / 2),
                            "tstop": float(tab["TIME"][i1 - 1] + dt / 2), "n_bins": int(i1 - i0),
                            "mean_soft_cps": float(out["SOFT"][0].mean() / dt),
                            "mean_hard_cps": float(out["HARD"][0].mean() / dt), **notes})
        if not segs:
            seginfo.append({"exposure": name, "segments": 0, **notes})
    M = len([s for s in seginfo if "n_bins" in s])
    if M == 0:
        return None
    f, C, PS, PH, M = lags.averaged_spectra(soft_segs, hard_segs, dt)
    return {"f": f, "C": C, "PS": PS, "PH": PH, "M": M, "noise_soft": noise_s / M, "noise_hard": noise_h / M,
            "segments": seginfo, "soft_segs": soft_segs, "hard_segs": hard_segs,
            "background_subtract": A["background_subtract"], "segment_s": A["segment_s"]}


def binned(sp, P):
    """The binned lag-frequency spectrum: lags.bin_spectra called exactly as lags.main calls it."""
    return lags.bin_spectra(sp["f"], sp["C"], sp["PS"], sp["PH"], sp["M"], sp["noise_soft"], sp["noise_hard"],
                            P["lags"]["freq_bin_factor"])


def no_nyquist(sp):
    """The spectrum without its Nyquist frequency, in the form compare.per_bin takes (as compare.load_r1)."""
    return {"f": sp["f"][:-1], "C": sp["C"][:-1], "PS": sp["PS"][:-1], "PH": sp["PH"][:-1], "M": sp["M"],
            "noise_soft": sp["noise_soft"], "noise_hard": sp["noise_hard"]}


def baseline_edges(sp, P):
    """The (lo, hi) edges lags.bin_spectra uses for this Fourier grid (as compare.calibrate)."""
    f = sp["f"][:-1]
    edges = [f[0] * (1 - 1e-9)]
    while edges[-1] < f[-1]:
        edges.append(edges[-1] * P["lags"]["freq_bin_factor"])
    return list(zip(edges[:-1], edges[1:]))


def rows_on(sp, pairs):
    """Our binned values on the given (lo, hi) bins, from compare.per_bin (which calls lags.bin_spectra)."""
    nn = no_nyquist(sp)
    return [b for b in (cmp.per_bin(nn, lo, hi) for lo, hi in pairs) if b is not None]


def wmean_rows(rows, lo, hi, reliable_only=True):
    """Inverse-variance weighted mean of the binned lags with lo <= f_mean < hi and error > 0, of the reliable bins
    only unless reliable_only is False. The same rule as wmean in lags.main (R1's summary number, A-14)."""
    if not rows:
        return None
    fm = np.array([r["f_mean_hz"] for r in rows])
    lag = np.array([r["lag_s"] for r in rows])
    err = np.array([r["lag_err_s"] for r in rows])
    rel = np.array([r["reliable"] for r in rows], bool)
    k = (fm >= lo) & (fm < hi) & (err > 0)
    if reliable_only:
        k &= rel
    if not k.any():
        return None
    wts = 1 / err[k] ** 2
    return {"f_range_hz": [lo, hi], "n_bins": int(k.sum()),
            "weighted_mean_lag_s": float(np.sum(wts * lag[k]) / wts.sum()),
            "error_s": float(wts.sum() ** -0.5)}


def csv_text(rows, header_lines):
    """The lag table in the lags stage's format (csv.DictWriter with its default line ending, 6 significant figures)."""
    fh = io.StringIO(newline="")
    for line in header_lines:
        fh.write(f"# {line}\n")
    w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
    w.writeheader()
    for row in rows:
        w.writerow({k: (f"{v:.6g}" if isinstance(v, float) else v) for k, v in row.items()})
    return fh.getvalue()


def data_lines(text: str) -> str:
    """The table without its comment lines."""
    return "".join(l for l in text.splitlines(keepends=True) if not l.startswith("#"))


# --------------------------------------------------------------------------- step 1: identity check
def identity_check(P):
    """Given R1's bands, this code must reproduce R1's outputs exactly."""
    L = P["lightcurves"]
    lcs = light_curves(P, L["bands_kev"], L["pattern_max"])
    ref = json.loads(R1_LC_HASHES.read_text())
    with tempfile.TemporaryDirectory() as tmp:
        lc_same = {}
        for lc in lcs:
            p = Path(tmp) / f"{lc['name']}_lc.fits"
            write_light_curve(p, lc)
            lc_same[lc["name"]] = file_hashes(p) == ref.get(p.name)
    lc_ok = bool(lc_same) and all(lc_same.values()) and set(ref) == {f"{n}_lc.fits" for n in lc_same}
    sp = spectrum(lcs, P)
    d = np.load(R1_NPZ)
    npz_ok = bool(sp["M"] == int(d["n_segments"]) and all(
        np.array_equal(sp[k], d[n]) for k, n in (("f", "freq"), ("C", "cross"), ("PS", "power_soft"),
                                                 ("PH", "power_hard"))))
    rows = binned(sp, P)
    with open(R1_CSV, newline="") as fh:
        r1_text = fh.read()
    csv_ok = data_lines(csv_text(rows, [])) == data_lines(r1_text)
    s1 = json.loads(R1_SUMMARY.read_text())
    want = {**s1["high_freq_mean_lag"], **s1["low_freq_mean_lag"]}
    got = {k: wmean_rows(rows, *v["f_range_hz"]) if v else None for k, v in want.items()}
    means_ok = got == want
    nn_rows = rows_on(sp, baseline_edges(sp, P))
    cols = ("f_mean_hz", "K", "lag_s", "lag_err_s", "coh_raw", "coh_intrinsic", "reliable")
    per_bin_ok = len(nn_rows) == len(rows) and all(
        np.allclose([a[c] for a in nn_rows], [b[c] for b in rows], rtol=1e-12, atol=0, equal_nan=True)
        for c in cols)
    return {"what": "Given R1's bands, the r2 code reproduces R1's outputs exactly",
            "bands_kev": L["bands_kev"],
            "light_curve_column_hashes_same_as_lightcurves_stage": lc_ok,
            "unbinned_cross_spectrum_same_as_lags_stage": npz_ok,
            "lag_table_rows_same_as_lag_frequency_csv": bool(csv_ok),
            "weighted_means_same_as_lags_summary": bool(means_ok),
            "per_bin_on_baseline_edges_same_as_bin_spectra": bool(per_bin_ok),
            "inputs": {"content_hashes.json": md5(R1_LC_HASHES), "unbinned_cross_spectrum.npz": md5(R1_NPZ),
                       "lag_frequency.csv": md5(R1_CSV), "summary.json": md5(R1_SUMMARY)},
            "passed": bool(lc_ok and npz_ok and csv_ok and means_ok and per_bin_ok)}


# --------------------------------------------------------------------------- steps 2 to 5
def run(P, bands, out_root: Path, registered=None, identity=None, label=None):
    """Compute the lags between bands['soft'] and bands['hard'] and everything PLAN.md lists, and write the outputs
    into out_root. The stage calls it once, with the R2 bands; the tests call it with R1's bands on a temporary
    folder."""
    L, A, R = P["lightcurves"], P["lags"], P["r2"]
    dt = float(L["dt_s"])
    lo, hi = R["f_range_hz"]
    out_dir = out_root / "output"
    out_dir.mkdir(parents=True, exist_ok=True)

    lcs = light_curves(P, bands, L["pattern_max"])
    hashes = {}
    for lc in lcs:
        p = out_dir / f"{lc['name']}_lc.fits"
        write_light_curve(p, lc)
        hashes[p.name] = file_hashes(p)
    json.dump(hashes, open(out_root / "content_hashes.json", "w"), indent=2)

    sp = spectrum(lcs, P)
    if sp is None:
        raise SystemExit("no segments selected")
    rows = binned(sp, P)
    M = sp["M"]
    test = lags.self_test(dt, len(sp["soft_segs"][0]), max(M, 4))
    srchk = lags.stingray_check(sp["soft_segs"], sp["hard_segs"], dt, sp["f"], sp["C"])

    soft, hard = kev(bands["soft"]), kev(bands["hard"])
    header = [f"Lag-frequency spectrum, 1H 0707-495, soft {soft} vs hard {hard} (EPIC-pn)"
              + (f" [{label}]" if label else ": R2 (results/r2/PLAN.md)"),
              "SIGN: lag_s > 0 means the HARD band lags the SOFT band; lag_s < 0 means SOFT lags HARD "
              "(as in Fabian et al. 2009 Fig. 3)",
              "produced by analysis/r2/r2.py; see analysis/r2/EXPLAIN.md"]
    with open(out_root / "lag_frequency.csv", "w", newline="") as fh:
        fh.write(csv_text(rows, header))
    np.savez(out_dir / "unbinned_cross_spectrum.npz", freq=sp["f"], cross=sp["C"], power_soft=sp["PS"],
             power_hard=sp["PH"], n_segments=M)

    # step 4: the R2 value (A-22)
    r2 = wmean_rows(rows, lo, hi)
    in_range = [{k: r[k] for k in ("f_lo_hz", "f_hi_hz", "f_mean_hz", "K", "lag_s", "lag_err_s", "coh_raw",
                                   "coh_intrinsic", "reliable")}
                for r in rows if lo <= r["f_mean_hz"] < hi]

    # step 5: reference variants (A-19) and our own spread
    pairs = baseline_edges(sp, P)
    variants = {}
    for name, (kind, val) in cmp.reference_specs().items():
        if kind == "edges":
            v_rows = rows_on(sp, cmp.shift_edges(pairs, val))
        else:
            seg_s, placement, cut = val
            assert cut == 1
            vsp = spectrum(lcs, P, segment_s=seg_s, placement=placement)
            v_rows = rows_on(vsp, pairs) if vsp else []
        variants[name] = wmean_rows(v_rows, lo, hi)
    with_value = {k: v["weighted_mean_lag_s"] for k, v in variants.items() if v}
    if r2 and with_value:
        worst = max(with_value, key=lambda k: abs(with_value[k] - r2["weighted_mean_lag_s"]))
        spread = {"value_s": abs(with_value[worst] - r2["weighted_mean_lag_s"]), "from": worst}
    else:
        spread = {"value_s": None, "from": None}
    spread.update({"rule": "largest |m_v - m| over the reference variants that have a value (PLAN.md)",
                   "left_out_no_reliable_bin": [k for k, v in variants.items() if not v]})

    # the sensitivity values PLAN.md lists (each reported alongside R2, never replacing it)
    lcs_alt = light_curves(P, bands, R["pattern_max_alt"])
    sp_alt = spectrum(lcs_alt, P)
    sp_nob = spectrum(lcs, P, background_subtract=not A["background_subtract"])
    broad = cmp.per_bin(no_nyquist(sp), lo, hi)
    sensitivity = {
        "f_range_alt": wmean_rows(rows, *R["f_range_alt_hz"]),
        "all_bins_reliable_or_not": wmean_rows(rows, lo, hi, reliable_only=False),
        "one_broad_bin": ({k: broad[k] for k in ("f_lo_hz", "f_hi_hz", "f_mean_hz", "n_freq", "K", "lag_s",
                                                  "lag_err_s", "coh_raw", "coh_intrinsic", "reliable")}
                          if broad else None),
        f"pattern_max_{R['pattern_max_alt']}": {"pattern_max": R["pattern_max_alt"], "n_segments": sp_alt["M"],
                                                 "value": wmean_rows(binned(sp_alt, P), lo, hi)},
        "background_subtract_" + str(not A["background_subtract"]).lower(): {
            "background_subtract": not A["background_subtract"], "n_segments": sp_nob["M"],
            "value": wmean_rows(binned(sp_nob, P), lo, hi)},
    }

    fm = np.array([r["f_mean_hz"] for r in rows])
    rel = np.array([r["reliable"] for r in rows], bool)
    summary = {
        "what": f"R2: inverse-variance weighted mean of the reliable binned lags between {soft} and {hard} with "
                f"frequency in [{lo:g}, {hi:g}) Hz, R1's method with only the bands changed (results/r2/PLAN.md, "
                "A-21, A-22). No F09 value is read here.",
        "label": label,
        "registration": {"tag": REG_TAG, "commit": registered},
        "plan": {"path": "results/r2/PLAN.md", "md5": md5(PLAN)},
        "sign_convention": f"lag > 0: hard ({hard}) lags soft ({soft}); lag < 0: soft lags hard",
        "bands_kev": bands, "pattern_max": L["pattern_max"], "dt_s": dt,
        "background_subtract": A["background_subtract"], "timing_gti": A["timing_gti"],
        "segment_s": A["segment_s"], "freq_bin_factor": A["freq_bin_factor"],
        "n_segments": M, "segments": sp["segments"],
        "counts": {lc["name"]: lc["counts"] for lc in lcs},
        "identity_check": identity,
        "r2": r2,
        "bins_in_range": in_range,
        "reliable_bins_f_range_hz": [float(fm[rel].min()), float(fm[rel].max())] if rel.any() else None,
        "reference_variants": variants,
        "own_spread": spread,
        "sensitivity": sensitivity,
        "self_test_sign": test,
        "stingray_cross_check": srchk,
    }
    json.dump(cmp.clean(summary), open(out_root / "summary.json", "w"), indent=2)
    plot(out_root / "lag_frequency.png", rows, r2, (lo, hi), soft, hard, M, A, L, label)
    return summary


def plot(path, rows, r2, rng, soft, hard, M, A, L, label):
    """Lag-frequency spectrum in the style of the lags stage's figure, with the R2 range and value, and coherence."""
    fm = np.array([r["f_mean_hz"] for r in rows])
    lag = np.array([r["lag_s"] for r in rows])
    err = np.array([r["lag_err_s"] for r in rows])
    rel = np.array([r["reliable"] for r in rows], bool)
    xerr = np.array([fm - np.array([r["f_lo_hz"] for r in rows]), np.array([r["f_hi_hz"] for r in rows]) - fm])
    fig, ax = plt.subplots(2, 1, figsize=(8, 8), sharex=True, gridspec_kw={"height_ratios": [2, 1]})
    ax[0].axvspan(*rng, color="0.92", zorder=0, label=f"R2 range [{rng[0]:g}, {rng[1]:g}) Hz")
    ax[0].errorbar(fm[rel], lag[rel], yerr=err[rel], xerr=xerr[:, rel], fmt="o", ms=4, color="k", lw=1,
                   label=f"reliable (intrinsic coherence defined, K >= {lags.MIN_K})")
    ax[0].errorbar(fm[~rel], lag[~rel], yerr=err[~rel], xerr=xerr[:, ~rel], fmt="o", ms=4, mfc="none",
                   color="0.6", lw=0.8, label="not reliable (noise-dominated or too few estimates)")
    if r2:
        m, e = r2["weighted_mean_lag_s"], r2["error_s"]
        ax[0].fill_between(rng, m - e, m + e, color="tab:blue", alpha=0.25, lw=0)
        ax[0].plot(rng, [m, m], color="tab:blue", lw=1.5,
                   label=f"weighted mean of reliable bins: {m:.1f} ± {e:.1f} s ({r2['n_bins']} bins)")
    else:
        ax[0].text(np.sqrt(rng[0] * rng[1]), 0, "no reliable bin in range", ha="center", va="bottom", fontsize=8)
    k = (rel if rel.any() else np.ones_like(rel)) & np.isfinite(lag) & np.isfinite(err)
    lo_y = min(-50.0, float(np.min(lag[k] - err[k]))) * 1.15
    hi_y = max(50.0, float(np.max(lag[k] + err[k]))) * 1.15
    off = (lag < lo_y) | (lag > hi_y)
    for x0, y0 in zip(fm[off], lag[off]):
        ax[0].annotate(f"{y0:.0f}", (x0, np.clip(y0, lo_y + 0.03 * (hi_y - lo_y), hi_y - 0.03 * (hi_y - lo_y))),
                       fontsize=7, color="0.4", ha="center")
    ax[0].axhline(0, color="grey", lw=0.8)
    ax[0].set_xscale("log")
    ax[0].set_ylim(lo_y, hi_y)
    ax[0].set_ylabel("lag (s)   [> 0: hard lags soft]")
    ax[0].legend(fontsize=8, loc="upper right")
    ax[0].set_title(f"1H 0707-495, {soft} vs {hard}: {M} segments x {A['segment_s'] / 1e3:.0f} ks, "
                    f"{A['timing_gti']}, PATTERN<={L['pattern_max']}" + (f"\n[{label}]" if label else ""),
                    fontsize=10)
    ci = np.array([r["coh_intrinsic"] for r in rows])
    cie = np.array([r["coh_intrinsic_err"] for r in rows])
    cr = np.array([r["coh_raw"] for r in rows])
    ax[1].errorbar(fm, ci, yerr=cie, fmt="o", ms=4, color="k", lw=1, label="intrinsic (VN97 eq. 8)")
    ax[1].plot(fm, cr, "s", ms=3, color="tab:blue", label="raw")
    ax[1].set_ylim(-0.1, 1.3)
    ax[1].set_ylabel("coherence")
    ax[1].set_xlabel("frequency (Hz)")
    ax[1].legend(fontsize=8)
    ax[1].set_xlim(fm.min() / 1.5, 0.06)
    plt.tight_layout()
    plt.savefig(path, dpi=110)
    plt.close(fig)


def main():
    commit, why = registration()
    if commit is None:
        raise SystemExit(f"R2 is not registered yet: {why}. results/r2/PLAN.md, step 3: the plan, the code and the "
                         f"tests are committed together and tagged {REG_TAG} before R2 is computed.")
    P = yaml.safe_load(open(ROOT / "params.yaml"))
    ident = identity_check(P)
    print(json.dumps(ident, indent=2))
    if not ident["passed"]:
        raise SystemExit("identity check FAILED: given R1's bands, this code does not reproduce R1")
    s = run(P, P["r2"]["bands_kev"], HERE, registered=commit, identity=ident)
    print(json.dumps({k: s[k] for k in ("n_segments", "r2", "own_spread", "reliable_bins_f_range_hz")}, indent=2))
    if not (s["self_test_sign"]["passed"] and s["stingray_cross_check"]["passed"]):
        raise SystemExit("self-test or Stingray cross-check FAILED; see analysis/r2/summary.json")


if __name__ == "__main__":
    main()
