# 1. Receiver skills before the throw and after the catch

**Question:** Do measures closer to receiver movement persist across passers better
than catch rate, yards per route run (YPRR) or target EPA per route?

**Hypothesis:** Separation adjusted for route context and yards after catch over
expected (YACOE) will be more stable across QB changes. Both remain sensitive to
which opportunities the offense creates.

**Inputs:** [Shared cohort and safeguards](README.md), `wr_route_outcomes`,
`game_tracking_*.csv`. Start without QB identities; add them for the final comparison.
Extends WR_VALUE §§15, 30–36.

## Steps

1. Build `wr_skill_availability` by WR, route, coverage, season and screen flag.
   Show separation availability per route and expected YAC availability per catch.
   [F13](../FINDINGS.md) reports 87.6% separation coverage and 247 receptions
   missing expected YAC. Keep missing observations distinct from zeros.
2. Measure separation on all observed releases, including untargeted routes.
   Compare man and zone separately (F4), and show screens separately. Use route,
   alignment, coverage, motion, cushion and game situation to estimate expected
   separation on held-out WRs. Report observed minus expected in yards.
3. For timing, join tracking on `(game_id, play_id, nfl_id)`. Check unique ordered
   `ball_snap` and `pass_forward` timestamps, frame gaps and agreement across WRs
   on the same play. Calculate elapsed seconds. Audit each season; F8 covers only
   a narrower cohort. Do not substitute pressure duration for release time.
4. On the same eligible routes compare raw separation, context adjustment,
   context plus release time, and context plus release time and QB. Allow timing
   to vary by route type if supported. An open WR can prompt an earlier throw;
   retain the version without timing so this part of receiver performance stays visible.
5. On eligible catches calculate `yards_after_catch − expected_yards_after_catch`.
   Compare raw YAC and YACOE by route and screen status. Report eligible catches.
   The supplied expectation does not establish that ball placement and blocking
   have been fully accounted for.

## Evaluation and decision

Produce `wr_skill_summary` with estimates, denominators and uncertainty per WR.
Plot separation against release time by route, then compare game split-half
reliability and [cross-QB stability](05_qb_changes.md) with production metrics
on common WRs. Use each metric's correct denominator.

Advance a measure to the Phase 5 scorecard if its coverage and repeatability support
player comparisons. Flag results driven by timing, screens or missingness. Without
full defender paths (F3), separation at a fixed time cannot be reconstructed reliably.
