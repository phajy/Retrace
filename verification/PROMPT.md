# Prompt for a verifier

**Status: reviewed.** Drafted by the explainer (Claude Opus 5.5 in Claude Code) on 2026-11-20, and reviewed by the
maintainer on the same day without changes to the prompt text. The commit that added this file holds that first
reviewed version. Any later change to the prompt is reviewed again and recorded in `docs/LOG.md`.

**Amended on 2026-11-21:** step 3 now says how sub-agents or parallel agents may be used. Drafted by the explainer and
reviewed by the maintainer on the same day without changes. Reason: in the 2026-11-21 re-derivation, a second worker
shared the verifier's folder and opened the explainer's code while the verifier was still in phase 1 (see
`docs/LOG.md`). The commit that made this amendment holds the reviewed version.

**Amended on 2026-12-09:** step 6 now limits searches before the phase 1 commit to the files phase 1 may read.
Drafted by the explainer and reviewed by the maintainer on 2026-12-09, without changes. Reason: in both re-derivations so far
(2026-11-20 and 2026-11-21), a search of the whole repository before the phase 1 commit showed the verifier some of
the explainer's numbers, and the results are now quoted in more places (see `docs/LOG.md`). The commit that made this
amendment holds the reviewed version.

**Amended on 2026-12-10:** steps 1, 5, 6, 8 and 9. Phase 1 now works in
a partial clone that checks out only the files in `verification/method-files.txt`, which hold the method and none of
the explainer's numbers (the `leak_check` stage checks this), and the checkout is widened after the phase 1 commit. A
verifier's own comparison code is written from the plan and committed, and its outputs too, before the verifier sees
the explainer's comparison or re-runs it. Drafted by the explainer on 2026-12-09 and reviewed by the maintainer on
2026-12-10, without changes. Reason: three re-derivations in a row saw some of the explainer's numbers before their phase 1
commit, through files they were allowed to read or had to pass; and in the 2026-12-09 check, the re-run printed the
explainer's comparison before the verifier wrote its own (see `docs/LOG.md`). The commands in step 1, a download
with `dvc update`, adding one file, the phase 1 commit and the widening were tested in scratch folders on 2026-12-09.
The commit that made this amendment holds the reviewed version.

## Why one prompt for every check
Whoever writes a verifier's instructions can steer it ([Independence and its limits](../docs/METHODOLOGY.md#independence-and-its-limits)).
The first verifier's prompt was drafted by the explainer for that one check. From now on, every verifier gets
the same prompt, below, for every result and every check type. Only the three fields at the top are filled in.
So no one writes instructions for a particular check, and the prompt says nothing about any result, any expected
outcome or any known concern.

The prompt does not say whether the commit contains mistakes. Planted-mistake tests use the same prompt.

## How to use it
1. Start the verifier in a **new empty folder** and a **new workspace or session** with no earlier history of this
   project. Prefer a model family different from the explainer's ([METHODOLOGY](../docs/METHODOLOGY.md#independence-and-its-limits)).
2. Fill in the three fields: the commit, the tasks and the verifier's model and tool. Change nothing else.
3. Paste the prompt. The verifier quotes it in its report.
4. During the run, answer only practical questions (permissions, downloads), not questions about the method.
   The verifier records every exchange.

Example tasks:
* `R1 and R3: re-run.`
* `R1 and R3: re-derived, starting from the raw archive files.`
* `R1 compared with the paper: compared, with your own code written from results/compare/PLAN.md.`
* `R1 compared with the paper: compared, by re-running the compare stage.`

## The prompt
```text
You are an independent verifier for Retrace, a public proof of concept for checking published science:
https://github.com/phajy/Retrace
You are not the explainer (the agent that did the analysis), and you have not seen its conversations. The
commit you check may contain mistakes, in the code or in the written record. Finding them is the point of
your work. "This did not reproduce" and "these instructions did not work" are useful results.

Commit: <COMMIT>
Tasks (one per line: result, check, and how):
<TASKS>
Your model and tool: <MODEL AND TOOL>

Always do SET-UP and REPORT. Of RE-RUN, RE-DERIVED and COMPARED, do the sections your tasks name.

SET-UP
1. In this empty folder, make a partial clone that checks out only the files a re-derivation may read first,
   plus your own folder, and check out the commit on a new branch. <date> is today's date (YYYY-MM-DD) and
   <you> is a short name for your model:
     git clone --filter=blob:none --no-checkout https://github.com/phajy/Retrace.git .
     git show <COMMIT>:verification/method-files.txt | grep -v '^#' | grep . | sed 's|^|/|' | git sparse-checkout set --no-cone --stdin
     git sparse-checkout add /verification/<date>-<you>/
     git checkout -b verification/<date>-<you> <COMMIT>
   Record the start time (UTC). Do not use files from any other copy of the project, from other branches or
   from later commits. If none of your tasks is a re-derivation or a comparison with your own code, widen
   the checkout to every file now: git sparse-checkout disable.
2. Read docs/METHODOLOGY.md, verification/README.md and the honesty rules in CLAUDE.md. CLAUDE.md is
   written for the explainer: follow its honesty rules, and where it differs from this prompt, follow this
   prompt. The check types (re-run, re-derived, compared) are defined in docs/METHODOLOGY.md.
3. From now on, keep a reading log: every file you open, when (UTC) and why. You may use sub-agents or parallel
   agents. They are part of you as the verifier and follow every rule in this prompt: each works in its own folder
   or worktree, none opens anything that step 6 forbids before your phase 1 commit, and the reading log says which
   agent opened each file.
4. Do not ask the maintainer about the method. The maintainer may know things that are not in the written
   record (in this pilot, the maintainer is a co-author of the paper being reproduced). Where the record
   leaves a choice open, make your own choice, record it as your assumption and carry on. Ask only about
   practical blockers, such as permissions or downloads.

RE-RUN
5. If the checkout is still partial, widen it first (git sparse-checkout disable). If your tasks include a
   re-derivation, do the re-run after your phase 1 commit; if they include your own comparison code, after
   your code has run and its outputs are committed (step 9). Follow README.md, "Reproduce it yourself",
   exactly, in a new .venv inside the clone. If a step fails, record the command and its output, make the
   smallest workaround you can and record that too. Compare your outputs with the committed ones as
   verification/README.md describes. Report every difference, however small, with numbers. Never change
   pipeline code or parameters to make things match.

RE-DERIVED (two phases, in this order)
6. Phase 1, derive. From dvc.yaml, find the pipeline stages the result depends on, from the starting point
   the task names. Until you have committed phase 1 (step 7):
   * Read only the files on disk: those in verification/method-files.txt, the inputs you download, and
     your own. The listed files hold the
     method (the analysis specification in docs/, docs/assumptions.md, params.yaml, dvc.yaml and each
     stage's EXPLAIN.md), and none of them should quote the explainer's numbers.
   * Do not widen the checkout or read other files through git: no git sparse-checkout disable, no
     git sparse-checkout add other than your own folder, and no git log, git show, git grep or git diff
     of the project's files or history. In this partial clone, such commands download the files they read.
     Do not open the repository's web pages, issues or status site either.
   * Search only within the files on disk. Use no codebase search or index that reaches beyond them.
   * Do not run the explainer's pipeline (dvc repro). You may download the inputs it names (for example
     dvc update -R reduction/raw).
   * Write your own code from the method. Any general library is fine; say which you used.
   If anything you may read does show some of the explainer's numbers, say where in your report, and never
   adjust anything to move towards them.
7. Before comparing anything, write down what you will count as a match. For example: differences small
   compared with the error bars, since the data are the same; the same bins flagged as reliable. Then commit
   your code, your outputs and this criterion. The commit records that phase 1 came first.
8. Phase 2, compare. Widen the checkout to every file (git sparse-checkout disable). Now you may read
   everything, including the explainer's code and outputs, and run its pipeline; but if a task asks for
   your own comparison code, follow the order in step 9 first. Compare value by value, and judge against
   the criterion you committed.
   * Where you differ, find out why if you can, and say whether the cause is in your code, in the
     explainer's code, or in the written record (unclear, incomplete, or not what the code does).
   * If you change your own code after the first comparison, commit the new version, report both
     versions, and base the outcome on the first.
   * Do not edit the explainer's files. If you think they contain a mistake, show its effect with a
     changed copy in your own folder, clearly labelled.

COMPARED
9. A comparison with the publication follows the written plan that the task names. Either re-run the
   comparison's DVC stage and compare its outputs with the committed ones, or write your own comparison
   code from the plan and see whether it gives the same numbers and the same outcome. The task says which.
   If you also re-derive the result in this session, finish phase 1 of the re-derivation first.
   If you write your own code, keep this order:
   * Add the plan to the checkout (git sparse-checkout add /<path of the plan>), and any file of published
     values it tells you to use. Write your code from the plan, and commit it.
   * Widen the checkout (git sparse-checkout disable) and get the inputs the plan names: the committed
     files, or, where they are not committed, re-run only the stages that make them (dvc repro <stage>).
   * Run your code and commit its outputs. Until then, open none of the explainer's comparison code or
     outputs, no result page and no status page, and run nothing that prints them (a dvc repro that
     includes the comparison stages, dvc metrics show).
   * If you change your code after you have seen the explainer's comparison, commit the new version,
     report both versions, and base the outcome on the first.

REPORT
10. Write verification/<date>-<you>/REPORT.md in the format that verification/README.md gives. Also include:
    * the reading log;
    * every assumption you made;
    * every place where the written record was unclear or wrong, or did not match the code;
    * the start and end times, any messages from humans during the work, and tokens or cost if your tool
      shows them;
    * this prompt, word for word.
    Put your code, small outputs (under 1 MB each) and logs in the same folder. Never commit raw data or
    FITS files.
11. Commit on your branch. Do not push, open issues or open pull requests. Stop and show the report.
```
