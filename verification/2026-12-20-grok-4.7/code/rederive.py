#!/usr/bin/env python3
"""Independent re-derivation of R1, R2 and R3 from the raw PPS files.

Written from the method files only (docs/, params.yaml, dvc.yaml, EXPLAIN.md).
Does not import or read the explainer's pipeline code.
"""
from __future__ import annotations

import json
import math
import os
from pathlib import Path

import numpy as np
import yaml
from astropy.io import fits
from astropy.wcs import WCS
from stingray.fourier import intrinsic_coherence

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parents[1] / "outputs_phase1"
ARCSEC_PER_SKYPIX = 0.05


def load_params():
    with open(ROOT / "params.yaml") as f:
        return yaml.safe_load(f)


def gti_overlap(t0, t1, starts, stops):
    """Length of overlap between [t0, t1] and the union of GTIs."""
    if t1 <= t0:
        return 0.0
    total = 0.0
    for a, b in zip(starts, stops):
        lo = t0 if t0 > a else a
        hi = t1 if t1 < b else b
        if hi > lo:
            total += hi - lo
    return total


def in_gtis(times, starts, stops):
    mask = np.zeros(times.shape, dtype=bool)
    for a, b in zip(starts, stops):
        mask |= (times >= a) & (times <= b)
    return mask


def merge_intervals(intervals):
    if not intervals:
        return np.zeros(0), np.zeros(0)
    iv = sorted(intervals)
    ms, me = [iv[0][0]], [iv[0][1]]
    for a, b in iv[1:]:
        if a <= me[-1] + 1e-9:
            me[-1] = max(me[-1], b)
        else:
            ms.append(a)
            me.append(b)
    return np.asarray(ms, float), np.asarray(me, float)


def sky_wcs(hdr):
    w = WCS(naxis=2)
    w.wcs.crpix = [hdr["REFXCRPX"], hdr["REFYCRPX"]]
    w.wcs.crval = [hdr["REFXCRVL"], hdr["REFYCRVL"]]
    w.wcs.cdelt = [hdr["REFXCDLT"], hdr["REFYCDLT"]]
    w.wcs.ctype = [hdr["REFXCTYP"], hdr["REFYCTYP"]]
    return w


def radec_to_sky(w, ra, dec):
    xy = w.wcs_world2pix([[ra, dec]], 1)[0]
    return float(xy[0]), float(xy[1])


def sky_to_radec(w, x, y):
    rd = w.wcs_pix2world([[x, y]], 1)[0]
    return float(rd[0]), float(rd[1])


def affine_fit(x, y, rawx, rawy):
    """Least-squares RAWX = a0 + a1 X + a2 Y, same for RAWY. Also inverse."""
    a = np.column_stack([np.ones(len(x)), x, y])
    coef_x, *_ = np.linalg.lstsq(a, rawx, rcond=None)
    coef_y, *_ = np.linalg.lstsq(a, rawy, rcond=None)
    pred_x = a @ coef_x
    pred_y = a @ coef_y
    rms = float(np.sqrt(np.mean((pred_x - rawx) ** 2 + (pred_y - rawy) ** 2)))
    # inverse: X,Y from RAWX,RAWY
    b = np.column_stack([np.ones(len(rawx)), rawx, rawy])
    inv_x, *_ = np.linalg.lstsq(b, x, rcond=None)
    inv_y, *_ = np.linalg.lstsq(b, y, rcond=None)
    return {
        "raw_from_sky": (coef_x, coef_y),
        "sky_from_raw": (inv_x, inv_y),
        "rms_pix": rms,
    }


def apply_affine(coef_pair, u, v):
    c0, c1 = coef_pair
    uu = np.asarray(u, float)
    vv = np.asarray(v, float)
    p = c0[0] + c0[1] * uu + c0[2] * vv
    q = c1[0] + c1[1] * uu + c1[2] * vv
    return p, q


def iterative_centroid(x, y, x0, y0, radius_pix, tol_pix=0.001, max_iter=50):
    cx, cy = float(x0), float(y0)
    n_used = 0
    for i in range(max_iter):
        d = np.hypot(x - cx, y - cy)
        sel = d < radius_pix
        n_used = int(sel.sum())
        if n_used == 0:
            raise RuntimeError("centroid selection empty")
        nx = float(x[sel].mean())
        ny = float(y[sel].mean())
        shift = math.hypot(nx - cx, ny - cy)
        cx, cy = nx, ny
        if shift < tol_pix:
            return cx, cy, i + 1, n_used, shift
    return cx, cy, max_iter, n_used, shift


def circle_grid(cx, cy, radius_arcsec, step_arcsec):
    r_pix = radius_arcsec / ARCSEC_PER_SKYPIX
    step_pix = step_arcsec / ARCSEC_PER_SKYPIX
    n = int(math.floor(radius_arcsec / step_arcsec))
    offsets = np.arange(-n, n + 1) * step_pix
    dx, dy = np.meshgrid(offsets, offsets, indexing="xy")
    dist = np.hypot(dx, dy)
    keep = dist < r_pix
    return cx + dx[keep], cy + dy[keep]


def process_filter(obsid, expo, params, raw_dir):
    ev_path = raw_dir / obsid / f"P{obsid}{expo}PIEVLI0000.FTZ"
    fb_path = raw_dir / obsid / f"P{obsid}{expo}FBKTSR0000.FTZ"
    fpar = params["filter"]

    with fits.open(ev_path) as hdul:
        hdr = hdul["EVENTS"].header
        data = hdul["EVENTS"].data
        gti = hdul["STDGTI04"].data
        gti_start = np.asarray(gti["START"], float)
        gti_stop = np.asarray(gti["STOP"], float)

    time = np.asarray(data["TIME"], float)
    pi = np.asarray(data["PI"], int)
    pattern = np.asarray(data["PATTERN"], int)
    flag = np.asarray(data["FLAG"], int)
    ccd = np.asarray(data["CCDNR"], int)
    x = np.asarray(data["X"], float)
    y = np.asarray(data["Y"], float)
    rawx = np.asarray(data["RAWX"], int)
    rawy = np.asarray(data["RAWY"], int)

    w = sky_wcs(hdr)
    x_obj, y_obj = radec_to_sky(w, hdr["RA_OBJ"], hdr["DEC_OBJ"])

    # Centroid sample: PATTERN <= 4, FLAG == 0, PI 300-10000 inclusive
    csel = (flag == 0) & (pattern <= 4) & (pi >= 300) & (pi <= 10000)
    radius_c_pix = fpar["centroid_radius_arcsec"] / ARCSEC_PER_SKYPIX
    cx, cy, n_iter, n_cent, last_shift = iterative_centroid(
        x[csel], y[csel], x_obj, y_obj, radius_c_pix
    )
    ra_c, dec_c = sky_to_radec(w, cx, cy)
    dra = (ra_c - hdr["RA_OBJ"]) * math.cos(math.radians(dec_c))
    ddec = dec_c - hdr["DEC_OBJ"]
    offset_arcsec = math.hypot(dra, ddec) * 3600.0

    # nearest FLAG==0 event CCD
    d_all = np.hypot(x[flag == 0] - cx, y[flag == 0] - cy)
    nearest_ccd = int(ccd[flag == 0][np.argmin(d_all)])

    # Affine fit on FLAG==0 CCD 4, thinned
    mfit = (flag == 0) & (ccd == 4)
    n_fit_all = int(mfit.sum())
    k = max(1, n_fit_all // 300000)
    idx = np.flatnonzero(mfit)[::k]
    fit = affine_fit(x[idx], y[idx], rawx[idx].astype(float), rawy[idx].astype(float))

    src_rawx, src_rawy = apply_affine(fit["raw_from_sky"], cx, cy)
    bkg_rawx = float(src_rawx) + fpar["bkg_drawx"]
    bkg_rawy = float(src_rawy)
    bkg_x, bkg_y = apply_affine(fit["sky_from_raw"], bkg_rawx, bkg_rawy)
    bkg_x, bkg_y = float(bkg_x), float(bkg_y)

    src_r_pix = fpar["src_radius_arcsec"] / ARCSEC_PER_SKYPIX
    bkg_r_pix = fpar["bkg_radius_arcsec"] / ARCSEC_PER_SKYPIX

    # Good-pixel mask from FLAG==0 CCD 4 events
    good = np.zeros((201, 65), dtype=bool)  # RAWY 0..200, RAWX 0..64
    mccd = (flag == 0) & (ccd == 4)
    good[rawy[mccd], rawx[mccd]] = True

    def effective_count(x0, y0, radius_arcsec):
        gx, gy = circle_grid(x0, y0, radius_arcsec, 0.5)
        rx, ry = apply_affine(fit["raw_from_sky"], gx, gy)
        px = np.rint(rx).astype(int)
        py = np.rint(ry).astype(int)
        ok = (px >= 0) & (px <= 64) & (py >= 0) & (py <= 200)
        n_good = int(np.sum(ok & good[np.clip(py, 0, 200), np.clip(px, 0, 64)]))
        return n_good, int(keep_count := gx.size)

    n_src_good, n_src_grid = effective_count(cx, cy, fpar["src_radius_arcsec"])
    n_bkg_good, n_bkg_grid = effective_count(bkg_x, bkg_y, fpar["bkg_radius_arcsec"])
    backrat = n_src_good / n_bkg_good if n_bkg_good else float("nan")

    # Regions: distance strictly less than radius; CCD 4
    d_src = np.hypot(x - cx, y - cy)
    d_bkg = np.hypot(x - bkg_x, y - bkg_y)
    in_src = d_src < src_r_pix
    in_bkg = d_bkg < bkg_r_pix
    src_on_ccd4 = float(np.mean(ccd[in_src] == 4)) if np.any(in_src) else float("nan")

    # Flare screen
    fl = fpar["flare"]
    fsel = (flag == fpar["flag"]) & (pattern == fl["pattern"]) & (pi >= fl["pi_min"]) & (pi <= fl["pi_max"])
    t_flare = time[fsel]
    t0 = float(gti_start[0])
    t_last = float(gti_stop[-1])
    bin_s = float(fl["bin_s"])
    n_fbins = int(math.ceil((t_last - t0) / bin_s - 1e-12))
    flare_keep = []
    n_flare_drop_empty = 0
    n_flare_reject = 0
    for i in range(n_fbins):
        a = t0 + i * bin_s
        b = a + bin_s
        exposed = gti_overlap(a, b, gti_start, gti_stop)
        if exposed <= 0:
            n_flare_drop_empty += 1
            continue
        counts = int(np.sum((t_flare >= a) & (t_flare < b)))
        rate = counts / exposed
        if rate < fl["threshold_cps"]:
            # intersection of this bin with STDGTIs
            for gs, ge in zip(gti_start, gti_stop):
                lo = max(a, gs)
                hi = min(b, ge)
                if hi > lo:
                    flare_keep.append((lo, hi))
        else:
            n_flare_reject += 1
    flare_start, flare_stop = merge_intervals(flare_keep)

    # Intersection length = R3 contribution
    inter = []
    for gs, ge in zip(gti_start, gti_stop):
        for fs, fe in zip(flare_start, flare_stop):
            lo = max(gs, fs)
            hi = min(ge, fe)
            if hi > lo:
                inter.append((lo, hi))
    inter_start, inter_stop = merge_intervals(inter)
    gti_inter_s = float(np.sum(inter_stop - inter_start)) if len(inter_start) else 0.0
    std_gti_s = float(np.sum(gti_stop - gti_start))

    # Kept events for later stages
    keep = (
        (flag == fpar["flag"])
        & (pattern <= fpar["pattern_keep_max"])
        & (pi >= fpar["pi_min"])
        & (pi <= fpar["pi_max"])
        & (ccd == 4)
        & in_gtis(time, gti_start, gti_stop)
    )

    events = {
        "time": time[keep],
        "pi": pi[keep],
        "pattern": pattern[keep],
        "x": x[keep],
        "y": y[keep],
        "in_src": in_src[keep],
        "in_bkg": in_bkg[keep],
    }

    summary = {
        "obsid": obsid,
        "expo": expo,
        "centroid_x": cx,
        "centroid_y": cy,
        "centroid_ra": ra_c,
        "centroid_dec": dec_c,
        "centroid_iterations": n_iter,
        "centroid_n_events": n_cent,
        "centroid_last_shift_pix": last_shift,
        "centroid_offset_arcsec": offset_arcsec,
        "nearest_ccd": nearest_ccd,
        "src_on_ccd4_fraction": src_on_ccd4,
        "affine_rms_pix": fit["rms_pix"],
        "affine_k": k,
        "src_rawx": float(src_rawx),
        "src_rawy": float(src_rawy),
        "bkg_x": bkg_x,
        "bkg_y": bkg_y,
        "bkg_rawx": bkg_rawx,
        "bkg_rawy": bkg_rawy,
        "n_src_grid": n_src_grid,
        "n_bkg_grid": n_bkg_grid,
        "n_src_good": n_src_good,
        "n_bkg_good": n_bkg_good,
        "backrat": backrat,
        "std_gti_s": std_gti_s,
        "flare_gti_s": float(np.sum(flare_stop - flare_start)) if len(flare_start) else 0.0,
        "gti_inter_s": gti_inter_s,
        "n_flare_bins": n_fbins,
        "n_flare_reject": n_flare_reject,
        "n_flare_drop_empty": n_flare_drop_empty,
        "n_kept_events": int(keep.sum()),
        "gti_start": gti_start.tolist(),
        "gti_stop": gti_stop.tolist(),
        "flare_start": flare_start.tolist(),
        "flare_stop": flare_stop.tolist(),
    }
    return events, summary, (gti_start, gti_stop, flare_start, flare_stop)


def build_lightcurve(events, gtis, params, bands_kev, pattern_max, backrat):
    dt = float(params["lightcurves"]["dt_s"])
    gti_start, gti_stop, flare_start, flare_stop = gtis
    t0 = float(gti_start[0])
    t_last = float(gti_stop[-1])
    n_bins = int(math.floor((t_last - t0) / dt))
    t_start = t0 + np.arange(n_bins) * dt
    t_stop = t_start + dt

    frac = np.array([gti_overlap(a, b, gti_start, gti_stop) / dt for a, b in zip(t_start, t_stop)])
    in_flare = np.array(
        [gti_overlap(a, b, flare_start, flare_stop) / dt for a, b in zip(t_start, t_stop)]
    )

    soft_lo, soft_hi = bands_kev["soft"]
    hard_lo, hard_hi = bands_kev["hard"]
    pi = events["pi"]
    pat = events["pattern"]
    tm = events["time"]
    src = events["in_src"]
    bkg = events["in_bkg"]
    pat_ok = pat <= pattern_max

    def counts(region, lo_kev, hi_kev):
        sel = region & pat_ok & (pi >= lo_kev * 1000.0) & (pi < hi_kev * 1000.0)
        tt = tm[sel]
        # bin index
        idx = np.floor((tt - t0) / dt).astype(int)
        ok = (idx >= 0) & (idx < n_bins)
        c = np.bincount(idx[ok], minlength=n_bins).astype(float)
        return c

    lc = {
        "t_start": t_start,
        "t_stop": t_stop,
        "dt": dt,
        "src_soft": counts(src, soft_lo, soft_hi),
        "bkg_soft": counts(bkg, soft_lo, soft_hi),
        "src_hard": counts(src, hard_lo, hard_hi),
        "bkg_hard": counts(bkg, hard_lo, hard_hi),
        "fracexp": frac,
        "in_flaregti": in_flare,
        "backrat": backrat,
        "n_bins": n_bins,
        "t0": t0,
    }
    return lc


def gap_runs(is_gap):
    runs = []
    n = len(is_gap)
    i = 0
    while i < n:
        if not is_gap[i]:
            i += 1
            continue
        j = i
        while j < n and is_gap[j]:
            j += 1
        runs.append((i, j))  # [i, j)
        i = j
    return runs


def valid_window_mask(is_gap, max_gap_bins):
    """Bins that may sit inside a window: fully exposed, or a short gap with good bins on both sides."""
    n = len(is_gap)
    ok = np.ones(n, dtype=bool)
    for i, j in gap_runs(is_gap):
        length = j - i
        bounded = i > 0 and j < n and (not is_gap[i - 1]) and (not is_gap[j])
        if length > max_gap_bins or not bounded:
            ok[i:j] = False
            # a long or unbounded gap also cannot be crossed; mark nothing else
    return ok


def choose_window(lc, segment_s, max_gap_fill_s):
    dt = lc["dt"]
    n_seg = int(round(segment_s / dt))
    max_gap_bins = int(round(max_gap_fill_s / dt))
    is_gap = lc["fracexp"] < (1.0 - 1e-9)
    n = lc["n_bins"]
    outside = (1.0 - lc["in_flaregti"]) * dt

    best = None
    # A window is allowed if every bin in it is allowed by the gap rule,
    # and the window does not start or end in a gap.
    allowed = valid_window_mask(is_gap, max_gap_bins)
    for start in range(0, n - n_seg + 1):
        sl = slice(start, start + n_seg)
        if is_gap[start] or is_gap[start + n_seg - 1]:
            continue
        if not np.all(allowed[sl]):
            continue
        # also reject if any gap run inside is too long (already covered) 
        score = float(np.sum(outside[sl]))
        if best is None or score < best["outside_s"] - 1e-12 or (
            abs(score - best["outside_s"]) <= 1e-12 and start < best["start_bin"]
        ):
            best = {
                "start_bin": start,
                "n_seg": n_seg,
                "outside_s": score,
                "t_start": float(lc["t_start"][start]),
                "t_stop": float(lc["t_stop"][start + n_seg - 1]),
            }
    if best is None:
        raise RuntimeError("no valid 100 ks window")
    return best


def fill_gaps(values, is_gap):
    values = np.asarray(values, float).copy()
    good = ~is_gap
    if not np.any(good):
        raise RuntimeError("no fully exposed bins")
    idx = np.arange(len(values))
    # numpy.interp: ends take nearest
    values[is_gap] = np.interp(idx[is_gap], idx[good], values[good])
    return values


def net_lightcurve(lc, background_subtract):
    br = lc["backrat"]
    if background_subtract:
        soft = lc["src_soft"] - br * lc["bkg_soft"]
        hard = lc["src_hard"] - br * lc["bkg_hard"]
        var_soft = lc["src_soft"] + (br ** 2) * lc["bkg_soft"]
        var_hard = lc["src_hard"] + (br ** 2) * lc["bkg_hard"]
    else:
        soft = lc["src_soft"].copy()
        hard = lc["src_hard"].copy()
        var_soft = lc["src_soft"].copy()
        var_hard = lc["src_hard"].copy()
    return soft, hard, var_soft, var_hard


def frequency_edges(f_min, f_max, factor):
    edges = [f_min * (1.0 - 1e-9)]
    while edges[-1] < f_max:
        edges.append(edges[-1] * factor)
        if len(edges) > 10000:
            raise RuntimeError("frequency edge loop failed")
    return np.asarray(edges, float)


def lag_spectrum(segments_soft, segments_hard, noise_soft, noise_hard, dt, freq_bin_factor):
    n = segments_soft[0].size
    T = n * dt
    freqs_all = np.fft.rfftfreq(n, d=dt)
    # drop zero and Nyquist: j = 1 .. n/2 - 1
    use = (freqs_all > 0) & (freqs_all < 0.5 / dt - 1e-15)
    freqs = freqs_all[use]

    C_acc = None
    Ps_acc = None
    Ph_acc = None
    n_seg = len(segments_soft)
    for s, h in zip(segments_soft, segments_hard):
        S = np.fft.rfft(s - s.mean())[use]
        H = np.fft.rfft(h - h.mean())[use]
        C = np.conjugate(H) * S
        Ps = np.abs(S) ** 2
        Ph = np.abs(H) ** 2
        if C_acc is None:
            C_acc, Ps_acc, Ph_acc = C, Ps, Ph
        else:
            C_acc = C_acc + C
            Ps_acc = Ps_acc + Ps
            Ph_acc = Ph_acc + Ph
    C_avg = C_acc / n_seg
    Ps_avg = Ps_acc / n_seg
    Ph_avg = Ph_acc / n_seg

    f_max = float(freqs[-1])
    f_min = float(freqs[0])
    edges = frequency_edges(f_min, f_max, freq_bin_factor)

    rows = []
    skipped = []
    for i in range(len(edges) - 1):
        flo, fhi = edges[i], edges[i + 1]
        in_bin = (freqs >= flo) & (freqs < fhi)
        m = int(np.sum(in_bin))
        if m == 0:
            skipped.append((float(flo), float(fhi)))
            continue
        C = C_avg[in_bin].mean()
        Ps = float(Ps_avg[in_bin].mean())
        Ph = float(Ph_avg[in_bin].mean())
        f_mean = float(freqs[in_bin].mean())
        phase = float(np.angle(C))
        lag = phase / (2.0 * math.pi * f_mean)
        coh = float((np.abs(C) ** 2) / (Ps * Ph)) if Ps > 0 and Ph > 0 else float("nan")
        K = n_seg * m
        if coh >= 1.0 or not np.isfinite(coh) or coh <= 0:
            phase_err = 0.0 if coh >= 1.0 else float("nan")
        else:
            phase_err = math.sqrt((1.0 - coh) / (2.0 * coh * K))
        lag_err = phase_err / (2.0 * math.pi * f_mean) if np.isfinite(phase_err) else float("nan")

        ic, ic_err = intrinsic_coherence(
            C,
            Ps,
            Ph,
            noise_soft,
            noise_hard,
            K,
            return_uncertainty=True,
            adjust_bias=False,
        )
        ic = float(np.asarray(ic).reshape(-1)[0])
        ic_err = float(np.asarray(ic_err).reshape(-1)[0])
        reliable = bool(np.isfinite(ic) and K >= 30)
        rows.append(
            {
                "f_lo_hz": float(flo),
                "f_hi_hz": float(fhi),
                "f_mean_hz": f_mean,
                "n_freq": m,
                "K": K,
                "lag_s": lag,
                "lag_err_s": lag_err,
                "phase_rad": phase,
                "phase_err_rad": phase_err,
                "coherence_raw": coh,
                "coherence_intrinsic": ic,
                "coherence_intrinsic_err": ic_err,
                "reliable": int(reliable),
                "power_soft": Ps,
                "power_hard": Ph,
                "cross_real": float(np.real(C)),
                "cross_imag": float(np.imag(C)),
            }
        )
    return rows, skipped, freqs, C_avg, Ps_avg, Ph_avg


def weighted_mean(rows, f_lo, f_hi, require_reliable=True):
    lags = []
    errs = []
    used = []
    for i, r in enumerate(rows):
        if not (r["f_mean_hz"] >= f_lo and r["f_mean_hz"] < f_hi):
            continue
        if require_reliable and not r["reliable"]:
            continue
        if not np.isfinite(r["lag_err_s"]) or r["lag_err_s"] <= 0:
            continue
        lags.append(r["lag_s"])
        errs.append(r["lag_err_s"])
        used.append(i)
    if not lags:
        return {"mean_s": None, "err_s": None, "n_bins": 0, "bin_indices": []}
    lags = np.asarray(lags)
    errs = np.asarray(errs)
    w = 1.0 / errs ** 2
    mean = float(np.sum(w * lags) / np.sum(w))
    err = float(np.sqrt(1.0 / np.sum(w)))
    return {"mean_s": mean, "err_s": err, "n_bins": len(lags), "bin_indices": used}


def write_lag_csv(path, rows, sign_comment):
    cols = [
        "f_lo_hz",
        "f_hi_hz",
        "f_mean_hz",
        "n_freq",
        "K",
        "lag_s",
        "lag_err_s",
        "phase_rad",
        "phase_err_rad",
        "coherence_raw",
        "coherence_intrinsic",
        "coherence_intrinsic_err",
        "reliable",
    ]
    with open(path, "w") as f:
        f.write("# Independent re-derivation; not the explainer's pipeline.\n")
        f.write(f"# {sign_comment}\n")
        f.write("# lag_s, lag_err_s, frequencies in Hz, times in s.\n")
        f.write(",".join(cols) + "\n")
        for r in rows:
            vals = []
            for c in cols:
                v = r[c]
                if c in ("n_freq", "K", "reliable"):
                    vals.append(str(int(v)))
                else:
                    vals.append(f"{v:.8g}" if np.isfinite(v) else "nan")
            f.write(",".join(vals) + "\n")


def self_test_sign():
    """Hard band delayed by +30 s should give a positive lag."""
    rng = np.random.default_rng(2009)
    dt = 10.0
    n = 10000
    delay_bins = 3  # 30 s
    segs_s, segs_h = [], []
    for _ in range(4):
        s = rng.normal(0.0, 1.0, n + delay_bins)
        h = s[:-delay_bins]
        s = s[delay_bins:]
        segs_s.append(s)
        segs_h.append(h)
    rows, *_ = lag_spectrum(segs_s, segs_h, 1.0, 1.0, dt, 1.4)
    lags = [r["lag_s"] for r in rows if 1e-4 <= r["f_mean_hz"] <= 3e-3]
    return float(np.median(lags)), lags


def extract_segments(lc, window, params):
    sl = slice(window["start_bin"], window["start_bin"] + window["n_seg"])
    is_gap = lc["fracexp"][sl] < (1.0 - 1e-9)
    soft, hard, var_s, var_h = net_lightcurve(lc, params["lags"]["background_subtract"])
    soft_w = fill_gaps(soft[sl], is_gap)
    hard_w = fill_gaps(hard[sl], is_gap)
    fully = ~is_gap
    mean_var_s = float(np.mean(var_s[sl][fully]))
    mean_var_h = float(np.mean(var_h[sl][fully]))
    n_seg_bins = window["n_seg"]
    noise_s = mean_var_s * n_seg_bins
    noise_h = mean_var_h * n_seg_bins
    n_gap = int(np.sum(is_gap))
    return soft_w, hard_w, noise_s, noise_h, n_gap


def main():
    os.environ.setdefault("MPLCONFIGDIR", str(OUT / "mpl"))
    OUT.mkdir(parents=True, exist_ok=True)
    params = load_params()
    raw_dir = ROOT / "reduction" / "raw"

    included = [e for e in params["exposures"] if e["include"]]
    print("Included exposures:", included)

    median_lag, _ = self_test_sign()
    print(f"Sign self-test median lag (hard delayed +30 s): {median_lag:.3f} s")
    if abs(median_lag - 30.0) > 1.0:
        raise SystemExit(f"sign self-test failed: {median_lag}")

    filter_summaries = []
    lcs_r1 = []
    lcs_r2 = []
    windows = []
    gti_total_s = 0.0

    for exp in included:
        obsid, expo = exp["obsid"], exp["expo"]
        print(f"\n=== filter {obsid} {expo} ===")
        events, fsum, gtis = process_filter(obsid, expo, params, raw_dir)
        print(
            f"  centroid offset {fsum['centroid_offset_arcsec']:.3f} arcsec, "
            f"BACKRAT {fsum['backrat']:.6f}, inter GTI {fsum['gti_inter_s']:.3f} s, "
            f"CCD {fsum['nearest_ccd']}"
        )
        if fsum["nearest_ccd"] != 4:
            raise SystemExit(f"source not on CCD 4 for {obsid} {expo}")
        filter_summaries.append(fsum)
        gti_total_s += fsum["gti_inter_s"]

        lc1 = build_lightcurve(
            events,
            gtis,
            params,
            params["lightcurves"]["bands_kev"],
            params["lightcurves"]["pattern_max"],
            fsum["backrat"],
        )
        lc2 = build_lightcurve(
            events,
            gtis,
            params,
            params["r2"]["bands_kev"],
            params["lightcurves"]["pattern_max"],
            fsum["backrat"],
        )
        win = choose_window(lc1, params["lags"]["segment_s"], params["lags"]["max_gap_fill_s"])
        print(
            f"  LC bins {lc1['n_bins']}, window start bin {win['start_bin']}, "
            f"outside flare {win['outside_s']:.3f} s"
        )
        lcs_r1.append(lc1)
        lcs_r2.append(lc2)
        windows.append(win)

    r3_ks = gti_total_s / 1000.0
    print(f"\nR3 gti_total_ks = {r3_ks:.6f}")

    def run_lags(lcs, label):
        segs_s, segs_h = [], []
        noise_s_list, noise_h_list = [], []
        gap_counts = []
        for lc, win in zip(lcs, windows):
            s, h, ns, nh, ng = extract_segments(lc, win, params)
            segs_s.append(s)
            segs_h.append(h)
            noise_s_list.append(ns)
            noise_h_list.append(nh)
            gap_counts.append(ng)
        noise_s = float(np.mean(noise_s_list))
        noise_h = float(np.mean(noise_h_list))
        rows, skipped, freqs, C, Ps, Ph = lag_spectrum(
            segs_s,
            segs_h,
            noise_s,
            noise_h,
            params["lightcurves"]["dt_s"],
            params["lags"]["freq_bin_factor"],
        )
        print(f"{label}: {len(rows)} bins, skipped empty {skipped}, noise S/H {noise_s:.4g} {noise_h:.4g}")
        print(f"  gap bins per window: {gap_counts}")
        return rows, skipped, noise_s, noise_h, gap_counts

    rows1, skipped1, ns1, nh1, gaps1 = run_lags(lcs_r1, "R1")
    rows2, skipped2, ns2, nh2, gaps2 = run_lags(lcs_r2, "R2")

    f_lo, f_hi = 7.0e-4, 5.0e-3
    r1_mean = weighted_mean(rows1, f_lo, f_hi, True)
    r2_mean = weighted_mean(rows2, params["r2"]["f_range_hz"][0], params["r2"]["f_range_hz"][1], True)
    r2_alt = weighted_mean(rows2, params["r2"]["f_range_alt_hz"][0], params["r2"]["f_range_alt_hz"][1], True)
    r2_all = weighted_mean(rows2, params["r2"]["f_range_hz"][0], params["r2"]["f_range_hz"][1], False)

    write_lag_csv(
        OUT / "r1_lag_frequency.csv",
        rows1,
        "lag > 0: hard (1-4 keV) lags soft (0.3-1 keV); lag < 0: soft lags hard",
    )
    write_lag_csv(
        OUT / "r2_lag_frequency.csv",
        rows2,
        "lag > 0: hard (3-7 keV) lags soft (0.5-1 keV); lag < 0: soft lags hard",
    )

    r1_summary = {
        "sign_self_test_median_lag_s": median_lag,
        "n_bins": len(rows1),
        "skipped_empty_bins": skipped1,
        "noise_soft": ns1,
        "noise_hard": nh1,
        "gap_bins_per_window": gaps1,
        "windows": windows,
        "high_freq_mean_lag": r1_mean,
        "reliable_bins": [i for i, r in enumerate(rows1) if r["reliable"]],
        "n_reliable": int(sum(r["reliable"] for r in rows1)),
    }
    r2_summary = {
        "n_bins": len(rows2),
        "skipped_empty_bins": skipped2,
        "noise_soft": ns2,
        "noise_hard": nh2,
        "gap_bins_per_window": gaps2,
        "windows": windows,
        "r2": r2_mean,
        "f_range_alt": r2_alt,
        "all_bins_reliable_or_not": r2_all,
        "reliable_bins": [i for i, r in enumerate(rows2) if r["reliable"]],
        "n_reliable": int(sum(r["reliable"] for r in rows2)),
    }
    r3_summary = {
        "gti_total_ks": r3_ks,
        "gti_total_s": gti_total_s,
        "per_exposure": [
            {
                "obsid": s["obsid"],
                "expo": s["expo"],
                "gti_inter_s": s["gti_inter_s"],
                "std_gti_s": s["std_gti_s"],
                "flare_gti_s": s["flare_gti_s"],
            }
            for s in filter_summaries
        ],
    }

    def dump(path, obj):
        with open(path, "w") as f:
            json.dump(obj, f, indent=2)
            f.write("\n")

    dump(OUT / "r1_summary.json", r1_summary)
    dump(OUT / "r2_summary.json", r2_summary)
    dump(OUT / "r3_summary.json", r3_summary)
    dump(OUT / "filter_summaries.json", filter_summaries)
    dump(
        OUT / "lightcurve_summaries.json",
        {
            "r1": [
                {
                    "n_bins": lc["n_bins"],
                    "src_soft_total": float(lc["src_soft"].sum()),
                    "src_hard_total": float(lc["src_hard"].sum()),
                    "bkg_soft_total": float(lc["bkg_soft"].sum()),
                    "bkg_hard_total": float(lc["bkg_hard"].sum()),
                    "backrat": lc["backrat"],
                }
                for lc in lcs_r1
            ],
            "r2": [
                {
                    "n_bins": lc["n_bins"],
                    "src_soft_total": float(lc["src_soft"].sum()),
                    "src_hard_total": float(lc["src_hard"].sum()),
                    "bkg_soft_total": float(lc["bkg_soft"].sum()),
                    "bkg_hard_total": float(lc["bkg_hard"].sum()),
                    "backrat": lc["backrat"],
                }
                for lc in lcs_r2
            ],
        },
    )
    print("\nR1 high-frequency mean:", r1_mean)
    print("R2:", r2_mean)
    print("Wrote", OUT)


if __name__ == "__main__":
    main()
