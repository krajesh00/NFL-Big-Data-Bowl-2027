# 2. Compare a receiver with other receivers using the same QB

**Question:** How much better or worse were throws to this WR than comparable throws
by the same passer to other receivers?

**Hypothesis:** Accounting for the passer's usual completion rate will change some
WR comparisons and improve performance estimates across QB changes.

**Inputs:** [Phase 1B](README.md), `qb_play_context`, `wr_qb_routes`. Extends
WR_VALUE §§16, 25–28. Start with completion rate; add yards, first downs and
EPA per target only where reference outcomes have comparable definitions.

## Steps

1. Build `qb_reference_plays` with one row per observed pass attempt. Verify
   completions, incompletions and interceptions; exclude sacks and scrambles from
   completion denominators. Separate identifiable targets from attempts with
   unknown recipients, throwaways and spikes. Missing prospect targets do not
   establish that a pass went to another WR.
2. Use confirmed targets to other eligible WRs as the primary comparison. Within
   QB, team and season, remove the focal WR's targets and all plays blocked by
   the evaluation split. For held-out scoring, use only training-fold references.
   Show remaining attempts, games and distinct receivers per QB.
3. Compare a simple QB average with a version grouped by throw-depth band and
   game situation. Choose bands and minimum support from opportunity counts before
   inspecting comparisons. Report unsupported targets and test coarser bands.
   Never treat an unavailable QB average as zero.
4. For every supported target, subtract the reference completion rate from the
   catch indicator. Average these differences across that WR's targets, weighting
   quarterbacks by actual target exposure. Multiply by 100 for percentage points.
   Example: 65% caught against a 58% reference gives **+7 percentage points**.
5. As a sensitivity check, use broader observed attempts only when the focal WR's
   targets can be excluded reliably. Label the population change and quantify
   unknown recipients. Keep play yards distinct from receiving yards.

## Evaluation and decision

Produce `qb_reference_support` and `wr_relative_performance`, with raw and
relative rates on identical targets, uncertainty and excluded counts. Plot
changes by WR and primary-QB share. Check [transfer across QBs](05_qb_changes.md).

Use as an interpretable benchmark when other-receiver support is adequate.
If only a few WRs qualify, retain it as a subgroup analysis. Differences in teammate
quality, play design and throw difficulty remain possible explanations. This comparison
addresses outcomes once targeted; it does not explain how targets were earned.
