# Stage 1 — fetch (raw data imports)

**What:** the EPIC-pn calibrated event lists (`PIEVLI`) and pn flare-background time series
(`FBKTSR`) from the XMM-Newton Processing Pipeline Subsystem (PPS) products for the four
2008 orbits of 1H 0707–495, plus the short extra exposure in orbit 2 (`PNU027`).

**How:** `reduction/fetch_imports.sh` runs `dvc import-url` from the HEASARC S3 mirror
(`https://nasa-heasarc.s3.amazonaws.com/xmm/data/rev0/<ObsID>/PPS/<file>`, anonymous).
Each `*.dvc` file records the source URL, the S3 ETag and size at import time, and the md5 of
the downloaded file. We don't store the raw data. `dvc update <file>.dvc` (or `dvc update -R reduction/raw`) downloads
the file again, checks it against the recorded checksum and reports if it has changed.

**Which processing (since 2026-12-20):** the archive's current files, processed by the PPS with SAS 21.0.0 in 2024
(header `SASVERS = xmmsas_20241108_1150-21.0.0`), *not* the SAS 8.0.0 used by Fabian et al. 2009 (assumption M-01 in
`docs/assumptions.md`). In the archive's S3 bucket these files carry the version ID `null`, so the URLs cannot name a
version. If HEASARC replaces a file again, `dvc update` reports a changed checksum rather than fetching other data
silently, and the pipeline has to be re-run on the new files.

**Why these files:** they are the starting point of reduction v0 (no SAS needed).

| ObsID | Exposure | Event list (bytes) | Header DATE-OBS → DATE-END | Mode / filter |
|---|---|---|---|---|
| 0511580101 | PNS001 | 212,228,962 | 2008-01-29T18:57 → 2008-01-31T04:43 | PrimeLargeWindow / Medium |
| 0511580201 | PNS001 | 206,056,733 | 2008-01-31T18:49 → 2008-02-01T23:11 | PrimeLargeWindow / Medium |
| 0511580201 | PNU027 | 26,556,420 | 2008-02-02T01:39 → 02:34 (3.3 ks) | PrimeLargeWindow / Medium |
| 0511580301 | PNU002 | 226,376,914 | 2008-02-02T20:19 → 2008-02-04T01:15 | PrimeLargeWindow / Medium |
| 0511580401 | PNU002 | 244,804,682 | 2008-02-04T22:15 → 2008-02-06T02:33 | PrimeLargeWindow / Medium |

## History: the 2019 processing (2026-11-19 to 2026-12-19)
* **The first imports** (2026-11-19) were the then-current files, processed with SAS 18.0.0 in 2019
  (`SASVERS = xmmsas_20190401_1820-18.0.0`), without a version ID in the URL.
* **Pinned** (2026-12-09): HEASARC replaced all ten files with the 2024 processing. The bucket kept the earlier
  versions, so each record's URL was given `?versionId=…`, naming the version first imported. The checksums, sizes and
  md5s were unchanged, so no stage downstream changed.
* **Gone** (found on 2026-12-19): HEASARC deleted the earlier versions between 2026-12-09, when a pinned download last
  worked, and 2026-12-19. Every pinned URL returned `NoSuchVersion`; DVC stopped rather than fetching other bytes.
  Both processings come from the same raw data (same `ODSVER` header). Why the archive reprocessed now is not known.
* **Decision (maintainer, 2026-12-19):** take the fallback recorded on 2026-12-10: import the current files and re-run
  the whole pipeline, as a new version of every result. No copy of the 2019 files is published (the project does not
  store raw data). The results on the 2019 processing, and every check of them, are tagged `pps-2019`. How far the
  change of processing moves each result is in
  [`results/checks/processing-2024/`](../../results/checks/processing-2024/RESULT.md) (a sensitivity test of M-01).
* **Running the `pps-2019` state** needs copies of the recorded 2019 files. Check out the tag, put each file in its
  `reduction/raw/<ObsID>/` folder, check its md5 against the `outs` md5 in its `.dvc` file, and run
  `dvc repro --downstream filter`. A plain `dvc repro` stops, because DVC checks each import's archive address when the
  file is not in its cache, and `dvc status` lists the raw files as "not in cache", which is expected.

## Checks run
**2026-11-19** (2019 processing):
* The file sizes from a fresh S3 listing match the sizes in `docs/pilot-1h0707-lags.md`
  (212, 206, 26.5, 226, 245 MB) and the sizes recorded in the `.dvc` files.
* `dvc status` reported the data and pipelines up to date after import.
* Header keywords (OBJECT = 1H0707-495, INSTRUME = EPN, SUBMODE = PrimeLargeWindow) were inspected for
  0511580101 PNS001 and 0511580201 PNU027.

**2026-12-09, when pinning:**
* For each file, the bucket's version list has exactly one version with the recorded ETag and size; that version's ID
  went into the URL.
* DVC rebuilt each record from the pinned URL without downloading (`dvc import-url --force --no-exec`, then
  `dvc commit`, which asks the archive for the version's ETag and size): the checksum, size and output md5 came out
  as recorded. Only the URL and the record's own md5 changed.
* `dvc status` reported the data and pipelines up to date, and `dvc update -R reduction/raw` changed no record.
* In a scratch clone with no data and no cache, `dvc update` of the smallest file downloaded the pinned version, with
  the recorded md5.

**2026-12-19 and 2026-12-20, after the pinned versions failed:**
* Each of the ten pinned URLs returned HTTP 404 with the S3 error `NoSuchVersion` (2026-12-19, 15:07 UTC; again on
  2026-12-20, 07:29 UTC). The bucket's version list for each file holds one version, `null`, last modified 2026-12-09,
  whose ETag is not the recorded checksum.
* The ten files in the maintainer's checkout matched the recorded md5s.
* In a fresh clone of main with those files copied in, `dvc repro` stopped at the imports, and
  `dvc repro --downstream filter` ran the filter, lightcurves, lags and r2 stages with every git-tracked output identical
  to the committed one (`git status` empty).
* The headers of one file in both processings (0511580201 PNU027 FBKTSR) were compared: same `ODSVER`; `SASVERS` and
  `DATE` changed from SAS 18.0.0 in 2019 to SAS 21.0.0 in 2024.

**2026-12-20, re-import of the 2024 processing:**
* `reduction/fetch_imports.sh --force` re-imported all ten files without a version ID. For each, the md5 of the
  downloaded file equals the `outs` md5 in its new record. For the five flare-background files, whose ETag is a plain
  md5, the recorded checksum equals it too; the event lists' ETags are multipart checksums, as before.
* All five event lists have OBJECT = 1H0707-495, INSTRUME = EPN, SUBMODE = PrimeLargeWindow, FILTER = Medium,
  `SASVERS = xmmsas_20241108_1150-21.0.0`, and the same `ODSVER` as the 2019 files. Their DATE-OBS and DATE-END are in
  the table above.
* `dvc update` of the smallest file (0511580201 PNU027 FBKTSR) left its record unchanged, and `dvc status` reported
  the data and pipelines up to date.
