# 5. Test receiver metrics across quarterback changes

**Question:** When a WR plays with a different passer, which measures of prior
performance remain useful?

**Hypothesis:** A useful adjustment should reduce excess variation across QB
changes while preserving meaningful differences between WRs.

**Inputs:** [Phase 1B](README.md) and raw WR_VALUE §25 metrics. Define the comparison
before selecting methods; add measures from Plans [1](01_receiver_skills.md),
[2](02_same_qb.md), [3](03_expected_performance.md) and [4](04_joint_effects.md)
as available. Extends §§30, 36–37.

## Design

1. Build `wr_qb_stints` by WR, team, season and QB using actual play assignments.
   Count games, routes, targets and catches separately. Flag mixed-QB games and
   short relief appearances. Keep each game intact when constructing splits.
2. Prefer same-WR, same-team, same-season QB changes. Compare with same-QB game
   splits of similar volume and time span. Analyze between-season changes and
   trades separately. Document how many WRs remain at each eligibility threshold.
3. Set minimum games and opportunities per side from exposure distributions,
   separately for routes, targets and catches. Freeze thresholds and sensitivity
   ranges before inspecting stability. If support is thin, present individual
   comparisons with uncertainty and defer pooled claims.
4. Compare role and context across stints: route mix, screens, alignment, coverage,
   down, distance, opponent and time to throw. Show raw results and comparable
   situations side by side. Report any observations lost to matching.

## Two tests

**Stability:** Compare absolute within-WR changes across QBs with changes between
same-QB game splits. Use original units within metrics and report rank consistency
across WRs. Check between-WR spread: a constant score would look perfectly stable
while providing no scouting information.

**Transfer:** Use prior games with QB A to estimate a known WR's performance with
QB B. Hold out the entire WR–QB B pairing and its shared plays. For forward
prediction, use only information available before the test period, including QB B's
other-receiver history. Report unseen-QB fallback separately. Compare raw and adjusted
methods against the same observed outcome on identical test opportunities. Keep
this known-WR test separate from player-disjoint prospect evaluation.

## Outputs and decision

Create `wr_qb_change_pairs` and `qb_transfer_scorecard`. Report eligible WRs,
pair counts, game counts, stability, held-out error and uncertainty. Weight WRs
equally in the primary summary; test volume weighting separately. Resample WRs
with their paired observations intact and check sensitivity to shared games.

Favor metrics that transfer well without collapsing player differences. QB changes
can follow injuries, performance decline or changes in game situation. Report
associations and uncertainty; a switch alone does not establish causality.
