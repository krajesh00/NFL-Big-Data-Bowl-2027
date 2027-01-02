# Separating receiver performance from quarterback context

Proposed extensions to [WR_VALUE](../plan/WR_VALUE.md). Future analyses belong in
[wr_success.py](../notebooks/wr_success/wr_success.py). These plans leave [Q1](../plan/Q1_Plan.md)
and its primary outcome unchanged.

**Question:** Which WR measures describe skills that persist when the passer changes?
The available observations can support comparisons across environments. They cannot
uniquely assign credit for a play to the QB and WR.

| Plan | Main deliverable | When to use it |
|---|---|---|
| [1. Receiver skills](01_receiver_skills.md) | Separation and post-catch measures | Start now; most measures need no QB identity |
| [2. Same-QB comparisons](02_same_qb.md) | Transparent baseline using other throws | After identifying passers |
| [3. Expected performance](03_expected_performance.md) | Outcome estimates for comparable opportunities | After checking context coverage and the simple baseline |
| [4. Joint QB and WR effects](04_joint_effects.md) | Estimates with uncertainty for connected groups | Only if the pairing data support it |
| [5. QB changes](05_qb_changes.md) | Test of performance across passers | Define comparisons early; evaluate each method as it becomes available |

## Shared preparation — Phase 1B, after §12

1. **Protect the split.** Use 2023–24 draft WRs for development across eligible seasons.
   Reserve the 2025 **draft class** for final evaluation. Notebook §§4, 6–7 currently
   compute some outcomes across both splits. Document that exposure, restrict future
   outcome audits and summaries to development, and show only structural counts for
   the holdout. Build a key list of plays involving held-out WRs using participation
   alone. Exclude those plays from auxiliary QB outcome baselines and model fitting;
   report overlap and resulting sample changes separately from the original cohort.
2. **Preserve denominators.** Start with all regular-season, non-nullified development
   WR routes, including flagged screens and unusual alignments. Reconcile against
   [F13](../FINDINGS.md): 30,662 routes, 59 WRs, 5,749 targets, 3,637 receptions.
   Keep the original tables. Record eligibility, unknowns and losses for each analysis.
3. **Recover passers.** The [dictionary](../docs/data_definition.md) lists no dedicated
   passer ID. Create `qb_play_context` with one row per `(game_id, play_id)`, after
   checking agreement of descriptions and possession team within plays. Extract the
   passer or dropback player from `play_description` separately for passes, sacks
   and scrambles. Store raw name, resolved identity, team, season, play type and
   resolution status. Check substitutions, name collisions, trick plays and aliases.
   Leave uncertain identities unknown; never assume the game starter took every snap.
4. **Validate before joining.** In `qb_parsing_audit`, report coverage by season,
   team and pass result. Manually review a seeded, stratified sample of matches
   and unresolved cases, including rare formats. Report agreement against the text
   separately from identity coverage. Join many-to-one to `wr_route_outcomes` as
   `wr_qb_routes`; verify route keys, counts and outcome totals are unchanged.
5. **Measure support.** Build `wr_qb_summary` by WR, QB, team and season, with games,
   routes, targets and receptions. Show primary-QB shares, multiple-QB WRs and
   multiple-WR QBs. Inspect connections separately for routes and targets. Audit
   the broader observed passing plays before using them as a reference population:
   prospect participation does not guarantee complete team coverage.

**Decision:** If parsing or overlap is weak, report which comparisons remain possible.
Continue Plan 1 and context-only analyses. Label team-season comparisons as such.
Do not infer a QB effect from team membership alone.

## Common evaluation rules

- Before comparing results, record eligibility thresholds, sensitivity ranges, folds,
  seeds and primary metrics. Compare methods on identical eligible rows. Show coverage
  relative to the full cohort, including WRs lost.
- For new-WR predictions, hold out entire WRs and remove their shared plays from
  training and reference statistics. Fit preprocessing and tuning inside training
  folds. Test draft-class transfer within development where feasible. Plan 5 separately
  defines a known-WR transfer test.
- Show uncertainty across WRs and account for repeated games and shared plays.
  Report negative findings, sparse samples and unsupported comparisons. Record verified
  data facts with notebook evidence in [FINDINGS.md](../FINDINGS.md).
- Feed results into WR_VALUE §§20, 25–30, 35–37. Assess availability, reliability,
  scoring relevance and cross-QB stability separately before selecting an outcome.
