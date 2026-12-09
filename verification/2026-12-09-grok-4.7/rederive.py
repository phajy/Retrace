#!/usr/bin/env python3
"""Independent re-derivation of R1, R2 and R3 from the raw PPS event lists.

Written from the method in README (Pipeline), docs/pilot-1h0707-lags.md,
docs/assumptions.md, params.yaml, dvc.yaml and the stage EXPLAIN.md files.
Does not import the explainer's pipeline code.

Libraries: numpy, astropy (FITS + WCS), stingray.fourier.intrinsic_coherence
(Vaughan & Nowak 1997 via Stingray 2.3.2, adjust_bias=False), PyYAML.
"""

from __future__ import annotations

import csv
import json
import os
import warnings
from pathlib import Path

# Stingray imports matplotlib. Keep its cache inside the workspace.
os.environ.setdefault(
    "MPLCONFIGDIR",
    str(Path(__file__).resolve().parent / ".mplconfig"),
)

import numpy as np
import yaml
from astropy.io import fits
from astropy.wcs import WCS
from stingray.fourier import intrinsic_coherence

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = Path(__file__).resolve().parent / "outputs"

DT_S = 10.0
WINDOW_S = 100_000.0
N_WINDOW = 10_000  # WINDOW_S / DT_S
FLARE_BIN_S = 100.0
ARCSEC_PER_DEG = 3600.0
FULL_EXPOSURE_TOL_S = 1e-6
TIE_TOL_S = 1e-3
CENTROID_TOL_PIX = 0.001
CENTROID_MAX_ITER = 50
SKY_TO_RAW_SAMPLE = 300_000


def load_params():
    with open(ROOT / "params.yaml") as f:
        params = yaml.safe_load(f)
    # compare_r2 holds the published lag. It is not an input to R1, R2 or R3.
    params.pop("compare_r2", None)
    return params


def merge_intervals(intervals):
    cleaned = [(float(a), float(b)) for a, b in intervals if b > a]
    if not cleaned:
        return []
    cleaned.sort()
    out = [list(cleaned[0])]
    for a, b in cleaned[1:]:
        if a <= out[-1][1]:
            out[-1][1] = max(out[-1][1], b)
        else:
            out.append([a, b])
    return [(a, b) for a, b in out]


def intersect_intervals(a, b):
    i = j = 0
    out = []
    while i < len(a) and j < len(b):
        lo = max(a[i][0], b[j][0])
        hi = min(a[i][1], b[j][1])
        if hi > lo:
            out.append((lo, hi))
        if a[i][1] <= b[j][1]:
            i += 1
        else:
            j += 1
    return out


def duration(intervals):
    return float(sum(b - a for a, b in intervals))


def overlap_duration(start, stop, intervals):
    total = 0.0
    for a, b in intervals:
        if b <= start:
            continue
        if a >= stop:
            break
        total += min(b, stop) - max(a, start)
    return float(total)


def in_intervals(time, intervals):
    """Half-open membership: START <= t < STOP."""
    if len(time) == 0 or not intervals:
        return np.zeros(len(time), dtype=bool)
    starts = np.array([a for a, _ in intervals], dtype=np.float64)
    stops = np.array([b for _, b in intervals], dtype=np.float64)
    idx = np.searchsorted(starts, time, side="right") - 1
    ok = idx >= 0
    inside = np.zeros(len(time), dtype=bool)
    sel = np.flatnonzero(ok)
    inside[sel] = time[sel] < stops[idx[sel]]
    return inside


def n_bins_covering(span_s, bin_s):
    """How many bins of width bin_s cover span_s, with a float tolerance.

    floor(span/bin) after adding 1e-8 bin, so a value that is an integer but
    lands just below it because of float64 still counts, and a value 0.01 bin
    short does not.
    """
    return int(np.floor(span_s / bin_s + 1e-8))


def sky_wcs(header_kw):
    w = WCS(naxis=2)
    w.wcs.crpix = [header_kw["REFXCRPX"], header_kw["REFYCRPX"]]
    w.wcs.crval = [header_kw["REFXCRVL"], header_kw["REFYCRVL"]]
    w.wcs.cdelt = [header_kw["REFXCDLT"], header_kw["REFYCDLT"]]
    w.wcs.ctype = ["RA---TAN", "DEC--TAN"]
    w.wcs.cunit = ["deg", "deg"]
    ra, dec = w.wcs_pix2world(header_kw["REFXCRPX"], header_kw["REFYCRPX"], 1)
    if abs(ra - header_kw["REFXCRVL"]) > 1e-8 or abs(dec - header_kw["REFYCRVL"]) > 1e-8:
        raise RuntimeError("WCS round-trip at the reference pixel failed")
    scale_x = abs(header_kw["REFXCDLT"]) * ARCSEC_PER_DEG
    scale_y = abs(header_kw["REFYCDLT"]) * ARCSEC_PER_DEG
    return w, scale_x, scale_y


def world_to_sky(w, ra_deg, dec_deg):
    x, y = w.wcs_world2pix(ra_deg, dec_deg, 1)
    return float(x), float(y)


def load_exposure(path):
    with fits.open(path) as hdul:
        header = hdul["EVENTS"].header
        ev = hdul["EVENTS"]
        data = {
            "TIME": np.asarray(ev.data["TIME"], dtype=np.float64),
            "RAWX": np.asarray(ev.data["RAWX"], dtype=np.int16),
            "RAWY": np.asarray(ev.data["RAWY"], dtype=np.int16),
            "X": np.asarray(ev.data["X"], dtype=np.float64),
            "Y": np.asarray(ev.data["Y"], dtype=np.float64),
            "PI": np.asarray(ev.data["PI"], dtype=np.int32),
            "FLAG": np.asarray(ev.data["FLAG"], dtype=np.int32),
            "PATTERN": np.asarray(ev.data["PATTERN"], dtype=np.int16),
            "CCDNR": np.asarray(ev.data["CCDNR"], dtype=np.int16),
        }
        gti_hdu = hdul["STDGTI04"].data
        gtis = merge_intervals(zip(gti_hdu["START"], gti_hdu["STOP"]))
        keywords = {
            "REFXCRPX": float(header["REFXCRPX"]),
            "REFXCRVL": float(header["REFXCRVL"]),
            "REFXCDLT": float(header["REFXCDLT"]),
            "REFYCRPX": float(header["REFYCRPX"]),
            "REFYCRVL": float(header["REFYCRVL"]),
            "REFYCDLT": float(header["REFYCDLT"]),
            "RA_OBJ": float(header["RA_OBJ"]),
            "DEC_OBJ": float(header["DEC_OBJ"]),
        }
    return data, gtis, keywords


def iterative_centroid(data, w, scale_x, scale_y, ra_obj, dec_obj, radius_arcsec):
    """Mean sky X, Y of PATTERN<=4, FLAG==0, PI in [300, 10000] within the radius."""
    base = (
        (data["FLAG"] == 0)
        & (data["PATTERN"] <= 4)
        & (data["PI"] >= 300)
        & (data["PI"] <= 10000)
    )
    x = data["X"]
    y = data["Y"]
    cx, cy = world_to_sky(w, ra_obj, dec_obj)
    r2_lim = radius_arcsec ** 2
    n_iter = 0
    for n_iter in range(1, CENTROID_MAX_ITER + 1):
        dx = (x - cx) * scale_x
        dy = (y - cy) * scale_y
        sel = base & (dx * dx + dy * dy <= r2_lim)
        n = int(sel.sum())
        if n == 0:
            raise RuntimeError("centroid lost all events")
        nx = float(x[sel].mean())
        ny = float(y[sel].mean())
        shift = float(np.hypot(nx - cx, ny - cy))
        cx, cy = nx, ny
        if shift < CENTROID_TOL_PIX:
            break
    else:
        raise RuntimeError(f"centroid did not converge in {CENTROID_MAX_ITER} steps")
    dx = (cx - world_to_sky(w, ra_obj, dec_obj)[0]) * scale_x
    dy = (cy - world_to_sky(w, ra_obj, dec_obj)[1]) * scale_y
    offset = float(np.hypot(dx, dy))
    return cx, cy, {"iterations": n_iter, "n_events": n, "offset_arcsec": offset, "shift_pix": shift}


def affine_sky_to_raw(data):
    """RAWX, RAWY as affine functions of sky X, Y. FLAG==0 on CCD 4, every k-th event."""
    m = (data["FLAG"] == 0) & (data["CCDNR"] == 4)
    idx = np.flatnonzero(m)
    n = int(idx.size)
    k = max(1, n // SKY_TO_RAW_SAMPLE)
    sample = idx[::k]
    x = data["X"][sample]
    y = data["Y"][sample]
    design = np.column_stack([np.ones(sample.size), x, y])
    rawx = data["RAWX"][sample].astype(np.float64)
    rawy = data["RAWY"][sample].astype(np.float64)
    coef_x, _, _, _ = np.linalg.lstsq(design, rawx, rcond=None)
    coef_y, _, _, _ = np.linalg.lstsq(design, rawy, rcond=None)
    pred_x = design @ coef_x
    pred_y = design @ coef_y
    rms_x = float(np.sqrt(np.mean((pred_x - rawx) ** 2)))
    rms_y = float(np.sqrt(np.mean((pred_y - rawy) ** 2)))
    linear = np.array([[coef_x[1], coef_x[2]], [coef_y[1], coef_y[2]]], dtype=np.float64)
    try:
        linear_inv = np.linalg.inv(linear)
    except np.linalg.LinAlgError as exc:
        raise RuntimeError("sky-to-RAW affine fit is singular") from exc
    return {
        "coef_x": coef_x,
        "coef_y": coef_y,
        "linear_inv": linear_inv,
        "offset": np.array([coef_x[0], coef_y[0]]),
        "k": k,
        "n_ccd4_flag0": n,
        "n_sample": int(sample.size),
        "rms_x": rms_x,
        "rms_y": rms_y,
    }


def sky_to_raw(fit, x, y):
    rawx = fit["coef_x"][0] + fit["coef_x"][1] * x + fit["coef_x"][2] * y
    rawy = fit["coef_y"][0] + fit["coef_y"][1] * x + fit["coef_y"][2] * y
    return rawx, rawy


def raw_to_sky(fit, rawx, rawy):
    delta = np.array([rawx, rawy], dtype=np.float64) - fit["offset"]
    # The stored coefficients already are the forward map. Invert via the
    # same linear system used at one point: solve M @ [x, y] = raw - offset.
    xy = fit["linear_inv"] @ delta
    return float(xy[0]), float(xy[1])


def circle_mask(x, y, cx, cy, radius_arcsec, scale_x, scale_y):
    dx = (x - cx) * scale_x
    dy = (y - cy) * scale_y
    return dx * dx + dy * dy <= radius_arcsec ** 2


def good_pixel_mask(data):
    m = (data["FLAG"] == 0) & (data["CCDNR"] == 4)
    pairs = np.stack([data["RAWX"][m], data["RAWY"][m]], axis=1)
    # Unique integer pixels that recorded a FLAG==0 event on CCD 4.
    uniq = np.unique(pairs, axis=0)
    return set(map(tuple, uniq.tolist()))


def circle_area(cx, cy, radius_arcsec, scale_x, scale_y, fit, good):
    """0.5 arcsec grid centred on the circle. Returns geometric area if every
    grid point lands on a good CCD-4 pixel, otherwise the grid area."""
    step = 0.5
    n = int(np.floor(radius_arcsec / step))
    ii = np.arange(-n, n + 1)
    gx, gy = np.meshgrid(ii, ii, indexing="ij")
    keep = (gx * step) ** 2 + (gy * step) ** 2 <= radius_arcsec ** 2
    gx = gx[keep].astype(np.float64)
    gy = gy[keep].astype(np.float64)
    xs = cx + gx * (step / scale_x)
    ys = cy + gy * (step / scale_y)
    rawx, rawy = sky_to_raw(fit, xs, ys)
    pix = np.stack([np.rint(rawx).astype(np.int64), np.rint(rawy).astype(np.int64)], axis=1)
    n_good = sum(1 for px, py in pix if (int(px), int(py)) in good)
    n_tot = int(pix.shape[0])
    geometric = float(np.pi * radius_arcsec ** 2)
    fully = n_good == n_tot and n_tot > 0
    grid_area = n_good * step * step
    return {
        "n_grid": n_tot,
        "n_good": n_good,
        "fully_on_good_pixels": fully,
        "area_arcsec2": geometric if fully else float(grid_area),
        "grid_area_arcsec2": float(grid_area),
        "geometric_area_arcsec2": geometric,
    }


def flare_gtis(data, standard_gtis, threshold_cps):
    """Full-field PATTERN==0, FLAG==0, PI in [10000, 12000], 100 s bins.

    Bins start at the first CCD-4 standard GTI start. A bin is kept when its
    rate, counts inside the standard GTIs divided by the in-GTI duration, is
    strictly below the threshold. The flare GTI is the full kept bin.
    """
    t0 = standard_gtis[0][0]
    t1 = standard_gtis[-1][1]
    n_bins = n_bins_covering(t1 - t0, FLARE_BIN_S)
    if t0 + n_bins * FLARE_BIN_S < t1 - FULL_EXPOSURE_TOL_S:
        n_bins += 1
    edges = t0 + np.arange(n_bins + 1, dtype=np.float64) * FLARE_BIN_S
    base = (
        (data["FLAG"] == 0)
        & (data["PATTERN"] == 0)
        & (data["PI"] >= 10000)
        & (data["PI"] <= 12000)
    )
    time = data["TIME"][base]
    inside = in_intervals(time, standard_gtis)
    time = time[inside]
    bin_id = np.searchsorted(edges, time, side="right") - 1
    valid = (bin_id >= 0) & (bin_id < n_bins)
    counts = np.bincount(bin_id[valid], minlength=n_bins).astype(np.float64)
    exposure = np.array(
        [overlap_duration(edges[i], edges[i + 1], standard_gtis) for i in range(n_bins)]
    )
    kept = []
    n_dropped_empty = 0
    for i in range(n_bins):
        if exposure[i] <= 0.0:
            n_dropped_empty += 1
            continue
        rate = counts[i] / exposure[i]
        if rate < threshold_cps:
            kept.append((float(edges[i]), float(edges[i + 1])))
    return merge_intervals(kept), {
        "n_bins": n_bins,
        "n_kept": len(kept),
        "n_dropped_no_exposure": n_dropped_empty,
        "counts_sum": float(counts.sum()),
    }


def exposure_fraction(edges, intervals):
    n = len(edges) - 1
    frac = np.empty(n, dtype=np.float64)
    width = edges[1] - edges[0]
    for i in range(n):
        frac[i] = overlap_duration(edges[i], edges[i + 1], intervals) / width
    # A bin that misses less than a microsecond is fully exposed.
    short = (width - frac * width) < FULL_EXPOSURE_TOL_S
    frac[short] = 1.0
    return frac


def build_light_curve(data, standard_gtis, flare, src_m, bkg_m, bands, scale_x, scale_y):
    t0 = standard_gtis[0][0]
    t1 = standard_gtis[-1][1]
    n = n_bins_covering(t1 - t0, DT_S)
    edges = t0 + np.arange(n + 1, dtype=np.float64) * DT_S
    fracexp = exposure_fraction(edges, standard_gtis)
    in_flare = exposure_fraction(edges, flare)
    time = data["TIME"]
    bin_id = np.searchsorted(edges, time, side="right") - 1
    in_grid = (bin_id >= 0) & (bin_id < n)
    flag_ok = data["FLAG"] == 0
    pattern_ok = data["PATTERN"] <= 4
    counts = {}
    for name, (lo, hi) in bands.items():
        pi_ok = (data["PI"] >= lo) & (data["PI"] < hi)
        for region, mask in (("src", src_m), ("bkg", bkg_m)):
            sel = in_grid & flag_ok & pattern_ok & pi_ok & mask
            counts[f"{region}_{name}"] = np.bincount(bin_id[sel], minlength=n).astype(np.float64)
    return {
        "t0": t0,
        "n": n,
        "edges": edges,
        "fracexp": fracexp,
        "in_flare": in_flare,
        "counts": counts,
        "span_s": float(n * DT_S),
    }


def window_is_valid(gap):
    """Gap runs at most 20 bins, and only with exposed bins on both sides."""
    if gap[0] or gap[-1]:
        return False
    n = len(gap)
    i = 0
    while i < n:
        if not gap[i]:
            i += 1
            continue
        j = i
        while j < n and gap[j]:
            j += 1
        if (j - i) > 20:
            return False
        if j >= n:
            return False
        i = j
    return True


def choose_window(lc, flare):
    n = lc["n"]
    if n < N_WINDOW:
        return None
    gap = lc["fracexp"] < 1.0
    t0 = lc["t0"]
    best = None
    n_valid = 0
    for start in range(0, n - N_WINDOW + 1):
        if not window_is_valid(gap[start : start + N_WINDOW]):
            continue
        n_valid += 1
        w0 = t0 + start * DT_S
        outside = WINDOW_S - overlap_duration(w0, w0 + WINDOW_S, flare)
        if best is None or outside < best[0] - TIE_TOL_S or (
            abs(outside - best[0]) <= TIE_TOL_S and start < best[1]
        ):
            best = (outside, start)
    if best is None:
        raise RuntimeError("no valid 100 ks window")
    outside, start = best
    sl = slice(start, start + N_WINDOW)
    gap_w = gap[sl]
    partial = (lc["fracexp"][sl] < 1.0) & (lc["fracexp"][sl] > 0.0)
    zero = lc["fracexp"][sl] <= 0.0
    return {
        "start_index": int(start),
        "offset_s": float(start * DT_S),
        "time_outside_flare_s": float(outside),
        "n_valid_windows": int(n_valid),
        "n_gap_bins": int(gap_w.sum()),
        "n_partial_bins": int(partial.sum()),
        "n_zero_bins": int(zero.sum()),
    }


def fill_segment(values, gap):
    idx = np.arange(values.size, dtype=np.float64)
    good = ~gap
    if good.sum() < 2:
        raise RuntimeError("segment does not have two exposed bins to interpolate")
    return np.interp(idx, idx[good], values[good])


def segment_fft(net, gap):
    filled = fill_segment(net, gap)
    filled = filled - filled.mean()
    spec = np.fft.rfft(filled)
    return spec[1:-1]


def noise_level(src, bkg, gap, backrat):
    var = src + (backrat ** 2) * bkg
    return float(var[~gap].mean() * N_WINDOW)


def frequency_grid():
    freqs = np.fft.rfftfreq(N_WINDOW, d=DT_S)
    fourier = freqs[1:-1]
    first = 1e-5 * (1.0 - 1e-9)
    edges = [first]
    while edges[-1] < fourier[-1]:
        edges.append(edges[-1] * 1.4)
    return fourier, np.asarray(edges, dtype=np.float64)


def bin_cross_spectrum(soft_specs, hard_specs, noise_soft, noise_hard):
    """Average C = conj(H)*S, |S|^2 and |H|^2 over segments, then over 1.4x bins."""
    fourier, edges = frequency_grid()
    c_seg = [np.conj(h) * s for s, h in zip(soft_specs, hard_specs)]
    ps_seg = [np.abs(s) ** 2 for s in soft_specs]
    ph_seg = [np.abs(h) ** 2 for h in hard_specs]
    c_mean = np.mean(c_seg, axis=0)
    ps_mean = np.mean(ps_seg, axis=0)
    ph_mean = np.mean(ph_seg, axis=0)
    bin_id = np.searchsorted(edges, fourier, side="right") - 1
    rows = []
    for i in range(len(edges) - 1):
        sel = bin_id == i
        n_freq = int(sel.sum())
        if n_freq == 0:
            continue
        f_mean = float(fourier[sel].mean())
        c_bin = np.mean(c_mean[sel])
        ps_bin = float(np.mean(ps_mean[sel]))
        ph_bin = float(np.mean(ph_mean[sel]))
        coh = float(np.abs(c_bin) ** 2 / (ps_bin * ph_bin))
        k = 4 * n_freq
        phase = float(np.angle(c_bin))
        lag = phase / (2.0 * np.pi * f_mean)
        if coh <= 0.0 or coh >= 1.0:
            lag_err = 0.0 if coh >= 1.0 else float("nan")
        else:
            phase_err = np.sqrt((1.0 - coh) / (2.0 * coh * k))
            lag_err = float(phase_err / (2.0 * np.pi * f_mean))
        rows.append(
            {
                "f_lo_hz": float(edges[i]),
                "f_hi_hz": float(edges[i + 1]),
                "f_mean_hz": f_mean,
                "n_freq": n_freq,
                "K": k,
                "lag_s": float(lag),
                "lag_err_s": float(lag_err),
                "coherence_raw": coh,
                "ps": ps_bin,
                "ph": ph_bin,
                "cross": complex(c_bin),
            }
        )
    cross = np.array([r["cross"] for r in rows])
    ps = np.array([r["ps"] for r in rows])
    ph = np.array([r["ph"] for r in rows])
    k_arr = np.array([r["K"] for r in rows])
    with warnings.catch_warnings():
        warnings.filterwarnings(
            "ignore",
            message="NaN values detected in intrinsic_coherence",
        )
        warnings.filterwarnings(
            "ignore",
            message="Zero values detected in intrinsic_coherence",
        )
        icoh, icoh_err = intrinsic_coherence(
            cross,
            ps,
            ph,
            float(noise_soft),
            float(noise_hard),
            k_arr,
            return_uncertainty=True,
            adjust_bias=False,
        )
    for r, g2, g2e in zip(rows, icoh, icoh_err):
        r["coherence_intrinsic"] = None if not np.isfinite(g2) else float(g2)
        r["coherence_intrinsic_err"] = None if not np.isfinite(g2e) else float(g2e)
        defined = bool(np.isfinite(g2))
        r["reliable"] = bool(defined and r["K"] >= 30)
        del r["ps"]
        del r["ph"]
        del r["cross"]
    return rows


def weighted_mean(rows, f_lo, f_hi):
    used = []
    for i, r in enumerate(rows):
        f = r["f_mean_hz"]
        if not (r["reliable"] and f_lo <= f < f_hi):
            continue
        err = r["lag_err_s"]
        if err is None or not np.isfinite(err) or err <= 0.0:
            continue
        used.append(i)
    if not used:
        return {"lag_s": None, "err_s": None, "n_bins": 0, "bin_indices": []}
    lags = np.array([rows[i]["lag_s"] for i in used])
    errs = np.array([rows[i]["lag_err_s"] for i in used])
    w = 1.0 / errs ** 2
    mean = float(np.sum(w * lags) / np.sum(w))
    err = float(1.0 / np.sqrt(np.sum(w)))
    return {"lag_s": mean, "err_s": err, "n_bins": len(used), "bin_indices": used}


def spectra_for_bands(lc, window, src_key, bkg_key, backrat):
    start = window["start_index"]
    sl = slice(start, start + N_WINDOW)
    gap = lc["fracexp"][sl] < 1.0
    src = lc["counts"][src_key][sl]
    bkg = lc["counts"][bkg_key][sl]
    net = src - backrat * bkg
    spec = segment_fft(net, gap)
    noise = noise_level(src, bkg, gap, backrat)
    return spec, noise, {
        "src_counts_window": float(src.sum()),
        "bkg_counts_window": float(bkg.sum()),
        "src_counts_exposed": float(src[~gap].sum()),
        "bkg_counts_exposed": float(bkg[~gap].sum()),
    }


def event_file(obsid, expo):
    return ROOT / "reduction" / "raw" / obsid / f"P{obsid}{expo}PIEVLI0000.FTZ"


def process_exposure(obsid, expo, params):
    path = event_file(obsid, expo)
    print(f"loading {path.name}", flush=True)
    data, gtis, keywords = load_exposure(path)
    if not gtis:
        raise RuntimeError(f"no STDGTI04 in {path.name}")
    w, scale_x, scale_y = sky_wcs(keywords)
    filt = params["filter"]
    cx, cy, cent = iterative_centroid(
        data,
        w,
        scale_x,
        scale_y,
        keywords["RA_OBJ"],
        keywords["DEC_OBJ"],
        filt["centroid_radius_arcsec"],
    )
    fit = affine_sky_to_raw(data)
    src_rawx, src_rawy = sky_to_raw(fit, cx, cy)
    bkg_rawx = float(src_rawx + filt["bkg_drawx"])
    bkg_rawy = float(src_rawy)
    bx, by = raw_to_sky(fit, bkg_rawx, bkg_rawy)
    radius = filt["src_radius_arcsec"]
    src_m = circle_mask(data["X"], data["Y"], cx, cy, radius, scale_x, scale_y)
    bkg_m = circle_mask(data["X"], data["Y"], bx, by, radius, scale_x, scale_y)
    src_not_ccd4 = int((src_m & (data["CCDNR"] != 4)).sum())
    good = good_pixel_mask(data)
    src_area = circle_area(cx, cy, radius, scale_x, scale_y, fit, good)
    bkg_area = circle_area(bx, by, radius, scale_x, scale_y, fit, good)
    if src_area["fully_on_good_pixels"] and bkg_area["fully_on_good_pixels"]:
        backrat = 1.0
    else:
        backrat = src_area["area_arcsec2"] / bkg_area["area_arcsec2"]
    flare, flare_info = flare_gtis(data, gtis, filt["flare"]["threshold_cps"])
    intersection = intersect_intervals(gtis, flare)
    bands = {}
    for label, pair in params["lightcurves"]["bands_kev"].items():
        bands[f"r1_{label}"] = (int(round(pair[0] * 1000)), int(round(pair[1] * 1000)))
    for label, pair in params["r2"]["bands_kev"].items():
        bands[f"r2_{label}"] = (int(round(pair[0] * 1000)), int(round(pair[1] * 1000)))
    # PI edges are integers in eV. round protects 0.3*1000 = 300.00000000000006.
    lc = build_light_curve(data, gtis, flare, src_m, bkg_m, bands, scale_x, scale_y)
    window = choose_window(lc, flare)
    info = {
        "obsid": obsid,
        "expo": expo,
        "centroid": cent,
        "centroid_rawx": float(src_rawx),
        "centroid_rawy": float(src_rawy),
        "background_rawx": bkg_rawx,
        "background_rawy": bkg_rawy,
        "fit_rms_x": fit["rms_x"],
        "fit_rms_y": fit["rms_y"],
        "fit_k": fit["k"],
        "fit_n_sample": fit["n_sample"],
        "scale_x_arcsec": scale_x,
        "scale_y_arcsec": scale_y,
        "src_events_not_on_ccd4": src_not_ccd4,
        "src_area": src_area,
        "bkg_area": bkg_area,
        "backrat": backrat,
        "standard_gti_s": duration(gtis),
        "flare_gti_s": duration(flare),
        "intersection_s": duration(intersection),
        "flare_info": flare_info,
        "n_bins": lc["n"],
        "span_s": lc["span_s"],
        "window": window,
        "bands_ev": {k: list(v) for k, v in bands.items()},
    }
    # Drop the event table before the spectra so the next file can be read.
    del data
    return lc, info, backrat


def run_pair(exposures_lc, src_soft_key):
    """src_soft_key is 'src_r1_soft' or 'src_r2_soft'. Hard and background follow."""
    soft_specs = []
    hard_specs = []
    noises_s = []
    noises_h = []
    counts = []
    src_hard_key = src_soft_key.rsplit("_", 1)[0] + "_hard"
    bkg_soft_key = "bkg_" + src_soft_key[len("src_") :]
    bkg_hard_key = "bkg_" + src_hard_key[len("src_") :]
    for lc, info, backrat in exposures_lc:
        if info["window"] is None:
            raise RuntimeError(f"missing window for {info['obsid']} {info['expo']}")
        spec_s, noise_s, cnt_s = spectra_for_bands(
            lc, info["window"], src_soft_key, bkg_soft_key, backrat
        )
        spec_h, noise_h, cnt_h = spectra_for_bands(
            lc, info["window"], src_hard_key, bkg_hard_key, backrat
        )
        soft_specs.append(spec_s)
        hard_specs.append(spec_h)
        noises_s.append(noise_s)
        noises_h.append(noise_h)
        counts.append({"soft": cnt_s, "hard": cnt_h, "obsid": info["obsid"], "expo": info["expo"]})
    rows = bin_cross_spectrum(
        soft_specs, hard_specs, float(np.mean(noises_s)), float(np.mean(noises_h))
    )
    return rows, float(np.mean(noises_s)), float(np.mean(noises_h)), counts


def self_test():
    """Sign test and the frequency grid stated in the lags EXPLAIN."""
    fourier, edges = frequency_grid()
    bin_id = np.searchsorted(edges, fourier, side="right") - 1
    occupied = []
    empty = []
    for i in range(len(edges) - 1):
        n = int(np.sum(bin_id == i))
        if n == 0:
            empty.append((float(edges[i]), float(edges[i + 1])))
        else:
            occupied.append(i)
    if len(occupied) != 25:
        raise AssertionError(f"expected 25 occupied bins, got {len(occupied)}")
    if len(empty) != 1:
        raise AssertionError(f"expected one empty bin, got {empty}")
    elo, ehi = empty[0]
    if not (1.3e-5 < elo < 1.5e-5 and 1.9e-5 < ehi < 2.0e-5):
        raise AssertionError(f"empty bin not the stated 1.4-1.96e-5 Hz bin: {empty}")
    if not (0.044 < edges[-2] < 0.046 and 0.062 < edges[-1] < 0.064):
        raise AssertionError(f"last bin is not 0.045-0.063 Hz: {edges[-2]}, {edges[-1]}")

    rng = np.random.default_rng(1)
    soft = []
    hard = []
    gap = np.zeros(N_WINDOW, dtype=bool)
    for _ in range(4):
        # hard[n] = soft[n-3]: a circular delay of 3 bins = 30 s.
        full = rng.normal(size=N_WINDOW)
        delayed = np.roll(full, 3)
        soft.append(segment_fft(full, gap))
        hard.append(segment_fft(delayed, gap))
    rows = bin_cross_spectrum(soft, hard, noise_soft=1.0, noise_hard=1.0)
    band = [r["lag_s"] for r in rows if 1e-4 <= r["f_mean_hz"] <= 3e-3]
    med = float(np.median(band))
    if not (29.0 <= med <= 31.0):
        raise AssertionError(f"sign/unit self-test median lag {med} s, expected +30")
    if med < 0:
        raise AssertionError("sign self-test returned a soft lag for a hard delay")
    print(f"self-test passed: 25 bins, empty bin {elo:.6e}-{ehi:.6e} Hz, median lag {med:.6f} s")
    return {"median_lag_s": med, "n_bins": len(rows), "empty_bin_hz": [elo, ehi]}


def json_ready(obj):
    if isinstance(obj, dict):
        return {k: json_ready(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [json_ready(v) for v in obj]
    if isinstance(obj, np.ndarray):
        return json_ready(obj.tolist())
    if isinstance(obj, np.floating):
        return None if not np.isfinite(obj) else float(obj)
    if isinstance(obj, np.integer):
        return int(obj)
    if isinstance(obj, float):
        return None if not np.isfinite(obj) else obj
    return obj


def write_csv(path, rows):
    fields = [
        "f_lo_hz",
        "f_hi_hz",
        "f_mean_hz",
        "n_freq",
        "K",
        "lag_s",
        "lag_err_s",
        "coherence_raw",
        "coherence_intrinsic",
        "coherence_intrinsic_err",
        "reliable",
    ]
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for r in rows:
            out = {k: r[k] for k in fields}
            out["reliable"] = int(bool(r["reliable"]))
            writer.writerow(out)


def strip_light_curve(info):
    """JSON metadata for one exposure, without the count arrays."""
    return json_ready(info)


def main():
    self_test_result = self_test()
    params = load_params()
    included = [e for e in params["exposures"] if e["include"]]
    processed = []
    for exp in included:
        lc, info, backrat = process_exposure(exp["obsid"], exp["expo"], params)
        processed.append((lc, info, backrat))
        w = info["window"]
        print(
            f"  {exp['obsid']} {exp['expo']}: centroid {info['centroid']['offset_arcsec']:.3f} arcsec, "
            f"fit rms {info['fit_rms_x']:.3f}/{info['fit_rms_y']:.3f} pix, "
            f"BACKRAT {backrat:.6f}, intersection {info['intersection_s']/1000:.4f} ks, "
            f"window +{w['offset_s']/1000:.3f} ks, outside flare {w['time_outside_flare_s']/1000:.3f} ks, "
            f"gaps {w['n_gap_bins']}",
            flush=True,
        )

    f_lo, f_hi = params["r2"]["f_range_hz"]
    # R1's summary range is the same interval (A-14). R2 stores it and says it
    # follows A-14. Both are [7e-4, 5e-3).
    r1_rows, r1_ns, r1_nh, r1_counts = run_pair(processed, "src_r1_soft")
    r1_mean = weighted_mean(r1_rows, f_lo, f_hi)
    r2_rows, r2_ns, r2_nh, r2_counts = run_pair(processed, "src_r2_soft")
    r2_mean = weighted_mean(r2_rows, f_lo, f_hi)

    r3_s = float(sum(info["intersection_s"] for _, info, _ in processed))
    result = {
        "self_test": self_test_result,
        "r3_gti_total_s": r3_s,
        "r3_gti_total_ks": r3_s / 1000.0,
        "r3_per_exposure_s": {
            f"{info['obsid']}_{info['expo']}": info["intersection_s"] for _, info, _ in processed
        },
        "exposures": [strip_light_curve(info) for _, info, _ in processed],
        "r1": {
            "noise_soft": r1_ns,
            "noise_hard": r1_nh,
            "counts": r1_counts,
            "high_freq_mean_lag_s": r1_mean["lag_s"],
            "high_freq_mean_err_s": r1_mean["err_s"],
            "high_freq_mean_n": r1_mean["n_bins"],
            "high_freq_mean_bin_indices": r1_mean["bin_indices"],
            "f_range_hz": [f_lo, f_hi],
            "bins": r1_rows,
        },
        "r2": {
            "noise_soft": r2_ns,
            "noise_hard": r2_nh,
            "counts": r2_counts,
            "mean_lag_s": r2_mean["lag_s"],
            "mean_err_s": r2_mean["err_s"],
            "mean_n": r2_mean["n_bins"],
            "mean_bin_indices": r2_mean["bin_indices"],
            "f_range_hz": [f_lo, f_hi],
            "bands_kev": params["r2"]["bands_kev"],
            "bins": r2_rows,
        },
    }
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    payload = json_ready(result)
    with open(OUT_DIR / "rederive.json", "w") as f:
        json.dump(payload, f, indent=2)
        f.write("\n")
    write_csv(OUT_DIR / "r1_lag_frequency.csv", r1_rows)
    write_csv(OUT_DIR / "r2_lag_frequency.csv", r2_rows)
    summary = {
        "r3_gti_total_ks": payload["r3_gti_total_ks"],
        "r3_per_exposure_s": payload["r3_per_exposure_s"],
        "r1_high_freq_mean_lag_s": payload["r1"]["high_freq_mean_lag_s"],
        "r1_high_freq_mean_err_s": payload["r1"]["high_freq_mean_err_s"],
        "r1_high_freq_mean_n": payload["r1"]["high_freq_mean_n"],
        "r1_n_reliable": sum(1 for r in r1_rows if r["reliable"]),
        "r2_mean_lag_s": payload["r2"]["mean_lag_s"],
        "r2_mean_err_s": payload["r2"]["mean_err_s"],
        "r2_mean_n": payload["r2"]["mean_n"],
        "r2_n_reliable": sum(1 for r in r2_rows if r["reliable"]),
        "windows": [
            {
                "id": f"{info['obsid']}_{info['expo']}",
                "offset_ks": info["window"]["offset_s"] / 1000.0,
                "outside_flare_ks": info["window"]["time_outside_flare_s"] / 1000.0,
                "n_gap_bins": info["window"]["n_gap_bins"],
                "intersection_ks": info["intersection_s"] / 1000.0,
                "centroid_offset_arcsec": info["centroid"]["offset_arcsec"],
                "fit_rms_x": info["fit_rms_x"],
                "backrat": info["backrat"],
            }
            for _, info, _ in processed
        ],
    }
    with open(OUT_DIR / "summary.json", "w") as f:
        json.dump(summary, f, indent=2)
        f.write("\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
