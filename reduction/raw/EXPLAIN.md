# Stage 1 — fetch (raw data imports)

**What:** the EPIC-pn calibrated event lists (`PIEVLI`) and pn flare-background time series
(`FBKTSR`) from the XMM-Newton Processing Pipeline Subsystem (PPS) products for the four
2008 orbits of 1H 0707–495, plus the short extra exposure in orbit 2 (`PNU027`).

**How:** `reduction/fetch_imports.sh` ran `dvc import-url` from the HEASARC S3 mirror
(`https://nasa-heasarc.s3.amazonaws.com/xmm/data/rev0/<ObsID>/PPS/<file>`, anonymous).
Each `*.dvc` file records the source URL, the S3 ETag and size at import time, and the md5 of
the downloaded file. We don't store the raw data. Each URL ends in `?versionId=…`, which names one
version of the file in the archive's S3 bucket, so it always means the same bytes. `dvc update <file>.dvc` (or
`dvc update -R reduction/raw`) downloads that version, checks it against the recorded checksum and reports if it
has changed or gone. **Those versions are no longer served, so `dvc update` now fails** (below).

**Why the version IDs:** HEASARC replaced all ten files on 2026-12-09 with a newer processing (SAS 21.0.0 products
made in 2024). The bucket keeps earlier versions, so the records were pinned to the versions first imported on
2026-11-19 (made in 2019; see below). Their checksums, sizes and md5s are unchanged, so no stage downstream changed.
How long HEASARC keeps earlier versions is not known. If one goes, `dvc update` fails rather than fetching other data,
and the fallback is to re-run the whole pipeline on the newer processing, as a new version of every result (decided by
the maintainer on 2026-12-10: acceptable for a proof of concept). The newer processing is also a possible sensitivity
test (assumption M-01).

**The pinned versions are gone (found on 2026-12-19):** HEASARC has deleted the earlier versions. Every pinned URL
returns `NoSuchVersion`, and each file now has a single version in the bucket, the 2024 processing, with the version ID
`null`, so it cannot be pinned. The deletion happened between 2026-12-09, when a pinned download last worked, and
2026-12-19. No other data were downloaded: DVC stops rather than fetching other bytes. The newer files come from the same
raw data (same `ODSVER` header), processed by the PPS with SAS 21.0.0 in 2024 instead of SAS 18.0.0 in 2019: a standard
reprocessing with newer software and calibration. Why the archive reprocessed now is not known.
* **Consequence:** until the pipeline is re-run on the newer processing, our results cannot be reproduced from public
  data. Anyone holding copies of the recorded files can still re-run: put each file in its `reduction/raw/<ObsID>/`
  folder, check its md5 against the `outs` md5 in its `.dvc` file, and run `dvc repro --downstream filter`. A plain
  `dvc repro` stops, because DVC checks each import's archive address when the file is not in its cache, and
  `dvc status` lists the raw files as "not in cache", which is expected.
* **Decision (maintainer, 2026-12-19):** take the recorded fallback: import the archive's current files and re-run the
  whole pipeline, as a new version of every result. No copy of the 2019 files is published (the project does not store
  raw data). The results on the 2019 processing, and every check of them, are tagged `pps-2019`.

**Why these files:** they are the starting point of reduction v0 (no SAS needed). The PPS lists
were processed by ESA with SAS 18.0.0 (header `SASVERS = xmmsas_20190401_1820-18.0.0`), *not*
the SAS 8.0.0 used by Fabian et al. 2009 (assumption M-01 in `docs/assumptions.md`).

| ObsID | Exposure | Event list (bytes) | Header DATE-OBS → DATE-END | Mode / filter |
|---|---|---|---|---|
| 0511580101 | PNS001 | 212,214,929 | 2008-01-29T18:57 → 2008-01-31T04:43 | PrimeLargeWindow / Medium |
| 0511580201 | PNS001 | 206,032,824 | 2008-01-31 → 2008-02-02 | PrimeLargeWindow / Medium |
| 0511580201 | PNU027 | 26,542,231 | 2008-02-02T01:39 → 02:34 (3.3 ks) | PrimeLargeWindow / Medium |
| 0511580301 | PNU002 | 226,362,026 | 2008-02-02 → 2008-02-04 | PrimeLargeWindow / Medium |
| 0511580401 | PNU002 | 244,785,334 | 2008-02-04 → 2008-02-06 | PrimeLargeWindow / Medium |

**Checks run (2026-11-19):**
* The file sizes from a fresh S3 listing match the sizes in `docs/pilot-1h0707-lags.md`
  (212, 206, 26.5, 226, 245 MB) and the sizes recorded in the `.dvc` files.
* `dvc status` reported the data and pipelines up to date after import.
* Header keywords (OBJECT = 1H0707-495, INSTRUME = EPN, SUBMODE = PrimeLargeWindow) were inspected for
  0511580101 PNS001 and 0511580201 PNU027.

**Checks run (2026-12-09), when pinning:**
* For each file, the bucket's version list has exactly one version with the recorded ETag and size; that version's ID
  went into the URL.
* DVC rebuilt each record from the pinned URL without downloading (`dvc import-url --force --no-exec`, then
  `dvc commit`, which asks the archive for the version's ETag and size): the checksum, size and output md5 came out
  as recorded. Only the URL and the record's own md5 changed.
* `dvc status` reported the data and pipelines up to date, and `dvc update -R reduction/raw` changed no record.
* In a scratch clone with no data and no cache, `dvc update` of the smallest file downloaded the pinned version, with
  the recorded md5.

**Checks run (2026-12-19 and 2026-12-20), after the pinned versions failed:**
* Each of the ten pinned URLs returned HTTP 404 with the S3 error `NoSuchVersion` (2026-12-19, 15:07 UTC; again on
  2026-12-20, 07:29 UTC). The bucket's version list for each file holds one version, `null`, last modified 2026-12-09,
  whose ETag is not the recorded checksum.
* The ten files in the maintainer's checkout match the recorded md5s.
* In a fresh clone of main with those files copied in, `dvc repro` stopped at the imports, and
  `dvc repro --downstream filter` ran the filter, lightcurves, lags and r2 stages with every git-tracked output identical
  to the committed one (`git status` empty).
* The headers of one file in both processings (0511580201 PNU027 FBKTSR) were compared: same `ODSVER`; `SASVERS` and
  `DATE` changed from SAS 18.0.0 in 2019 to SAS 21.0.0 in 2024.
