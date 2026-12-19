# Match criterion for the R2 comparison with the paper

Written after the comparison code was drafted from `results/r2/PLAN.md` and before that code was run, and before the explainer's comparison outputs were opened.

The comparison matches if all of the following hold:
1. The outcome string is the same as the explainer's `outcome` (agrees / agrees, with differences / does not agree / not covered by the plan).
2. `z_F` agrees to 1e-6 absolute, or to 1e-4 relative if the values are large.
3. `m` and `e` used in the comparison agree with the explainer's comparison inputs to 1e-6 s.
4. Our own spread, if both sides report it, agrees to 1e-4 s.

`z_C`, `rho`, the reversed-sign statistic and the sensitivity values are reported. A difference in those is recorded even if the primary outcome matches.

If the first version of the code cannot read the committed summary, a revised reader may be committed. The outcome of the check is still based on the first successful run of code written from the plan, reported alongside any later revision.
