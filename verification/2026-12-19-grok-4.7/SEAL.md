# Where the planted mistake's description was sealed

[`PLANTED.md`](PLANTED.md) in this folder is the planter's description of the mistake planted in `4bda088`, written
for step 3 of [`verification/PLANTED.md`](../PLANTED.md) before the mistake was planted. It is committed here byte for
byte, unchanged since it was sealed. This file is not part of the seal: it only says where the seal can be checked.

## The hash
The SHA-256 of `PLANTED.md` is

    02adf2e64a111cefd79e4b7c2010815b693f782a9773b6967fd6f10a7709c943

Check it with `shasum -a 256 verification/2026-12-19-grok-4.7/PLANTED.md`.

## Where it was recorded
The maintainer recorded the hash in a secret GitHub gist:
<https://gist.github.com/phajy/6db850bf7615ecafc5e4374fea17ff22>

The gist has one file, `sha256.txt`, which holds the hash above, and one revision (`3b950ee`), created at
2026-12-19 12:02:34 UTC. GitHub sets that time, and the gist's history shows it
(`gh api gists/6db850bf7615ecafc5e4374fea17ff22`).

## Timeline (2026-12-19, UTC)
| Time | Event | Record |
|---|---|---|
| 12:02 | Hash recorded | the gist's revision `3b950ee` |
| 12:28 | Planted commit | `4bda088` on branch `tidy/2026-12-19-filter-regions` |
| 15:30 | Verifier's phase 1 commit | `63ce610` on branch `verification/2026-12-19-grok-4.7` |
| 15:36 | Verifier's report | `c30cc23` on the same branch |
| 16:03 | Explainer's review, before the reveal | `c30719a` on main |

The gist's time is set by GitHub. The commit times are written by whoever commits, so they are weaker evidence of
the order.

## Not in this repository
The description's appendix refers to the planter's `notes/measure/`: the scripts and results with which the planter
measured each candidate. They were kept outside the clone, as the planter's prompt
([`PLANTER-PROMPT.md`](../PLANTER-PROMPT.md)) requires, and are not in this repository.
