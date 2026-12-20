# Verifier assumptions (phase 1)

Choices the written method left open, and the choice made here. None of these was
adjusted after seeing the explainer's numbers (those files were not on disk).

## Filter
1. **Sky coordinates.** Event `X`,`Y` are treated as the same 1-based sky pixels as the
   `REFX*`/`REFY*` TAN WCS. RA_OBJ/DEC_OBJ are converted with `astropy.wcs.WCS`.
   Distances in arcseconds use 0.05 arcsec per sky pixel (`|CDELT| = 1.388…e-5 deg`).
2. **GTI membership.** An event is inside a GTI when `START <= TIME <= STOP`.
3. **Centroid CCD check.** After the centroid converges, the nearest FLAG==0 event to
   the centroid must have `CCDNR == 4`.
4. **Affine RAW↔sky fit.** Ordinary least squares of RAWX and RAWY on sky X and Y
   (and the inverse) using the thinned FLAG==0 CCD-4 sample. The same affine map is
   used both to place the background centre and to map the 0.5″ effective-area grid.
5. **Background centre.** Source centroid sky position → RAW via the inverse affine
   map; add `bkg_drawx = -25` to RAWX; keep RAWY; map back to sky with the forward
   affine map. The source is required to sit on CCD 4; the background centre is not
   separately required to stay on the chip, but grid points that land off the good-pixel
   mask do not count.
6. **Good-pixel mask.** A RAW pixel is good if it recorded at least one FLAG==0 event
   on CCD 4 (any PATTERN, any PI).
7. **Effective-area grid.** Square lattice centred on the circle, spacing 0.5″,
   covering offsets from −35″ to +35″ inclusive, keeping points with distance
   strictly less than 35″. Each point is mapped to RAW and rounded to the nearest
   integer pixel (`numpy.rint`). `BACKRAT = N_good_src / N_good_bkg`.
8. **Flare GTIs.** Each kept 100 s bin contributes the intersection of
   `[bin_start, bin_end]` with the CCD-4 standard GTIs. Adjacent pieces are merged.
   R3 is the summed length of those intersected intervals over the four included
   exposures, in ks.
9. **Flare-bin GTI time.** Overlap of `[bin_start, bin_end]` with the CCD-4 standard
   GTIs. Bins with zero overlap are dropped. Rate uses that overlap as the denominator.
10. **Last flare bin.** Number of bins is `ceil((last_stop − first_start) / 100)`, so
    the last bin reaches to or past the last stop.
11. **Cleaned events** also require `CCDNR == 4`, because the source and background
    circles are on CCD 4.

## Light curves
12. **Band edges.** Soft/hard limits in `params.yaml` are keV; PI is eV, so the cuts
    are PI in `[1000*lo, 1000*hi)` eV.
13. **Bin membership.** Bin `i` is `[t0 + i*dt, t0 + (i+1)*dt)`. An event at the last
    grid end is excluded (the grid already dropped a final partial bin).
14. **FRACEXP / IN_FLAREGTI.** Overlap of the bin with CCD-4 standard GTIs, and with
    the flare GTIs of assumption 8, divided by `dt`. A bin is fully exposed when
    `FRACEXP >= 1 − 1e-9`.

## Lags
15. **Window placement.** Candidate windows are 10 000 consecutive 10 s bins
    (100 ks) whose every gap run is ≤ 20 bins and is bounded by fully exposed bins
    (a window may not start or end inside a gap). Among those, choose the window
    that minimises the summed time outside the flare GTIs
    (`sum((1 − IN_FLAREGTI) * dt)`). Ties take the earliest start.
16. **Gap fill.** `numpy.interp` on bin centre times, using fully exposed bins.
    Ends inside a gap take the nearest fully exposed value (the method says this
    does not happen in the baseline).
17. **Background subtraction.** `net = src − BACKRAT * bkg` per bin, after gap
    identification and before interpolation (gap bins are then overwritten by
    interpolation, so their counts are unused).
18. **FFT.** Mean-subtract each 10 000-bin segment, `numpy.fft.rfft`, no window
    other than the rectangular one. Cross spectrum `C = conj(H) * S`. Average over
    the four segments first, then over Fourier frequencies in the geometric bin
    (plain mean, not weighted).
19. **Frequency of a bin.** `f_mean_hz` is the arithmetic mean of the Fourier
    frequencies in the bin. Lag = `angle(C) / (2 π f_mean_hz)` with `numpy.angle`
    in (−π, π].
20. **Lag error.** `phase_err / (2 π f_mean_hz)` with
    `phase_err = sqrt((1 − γ²) / (2 γ² K))` and raw coherence
    `γ² = |C|² / (P_S P_H)`. If `γ² >= 1`, the error is set to 0.
21. **Reliability.** Stingray `intrinsic_coherence(..., adjust_bias=False)` is
    defined (not NaN) and `K >= 30`. Soft band is passed as power1, hard as power2.
22. **Poisson noise.** As stated in `analysis/lags/EXPLAIN.md`: mean per-bin
    variance of fully exposed bins, times 10 000, averaged over the four windows.
23. **High-frequency mean (R1 summary and R2).** Inverse-variance weighted mean of
    reliable bins whose `f_mean_hz` is in `[7e-4, 5e-3)`. Error `(Σ 1/σ²)^(−1/2)`.
24. **R2 windows.** The same four windows as R1, because placement uses only
    exposure and flare times.

## R3
25. R3 is `totals.gti_total_ks` as defined in assumption 8, four included exposures
    only (PNU027 excluded, A-01).
