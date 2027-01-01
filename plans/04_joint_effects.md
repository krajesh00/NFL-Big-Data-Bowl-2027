# 4. Estimate QB and WR effects jointly

**Question:** Is there enough overlap in QB–WR pairings to estimate separate
passer and receiver contributions to completion probability?

**Hypothesis:** Combining information across related pairings can improve estimates
for smaller samples, provided that enough receivers change QBs or share passers.

**Inputs:** [Phase 1B](README.md), confirmed development targets and the context
specification from [Plan 3](03_expected_performance.md). Extends WR_VALUE §§25–30.

## Feasibility gate

1. Build `qb_wr_edges` with targets and games per QB–WR pair. Draw a network
   linking each QB to the WRs they targeted. Summarize connected groups, WRs
   with multiple QBs, QBs with multiple WRs and dependence on low-volume links.
2. Repeat after removing sparse links and within training folds. Check whether
   QB changes coincide entirely with team or season changes.
3. If groups are isolated or conclusions depend on a handful of targets, restrict
   comparisons to supported groups or stop at Plan 3. Do not rank disconnected
   groups as if the data directly compared their players.

## Model and checks

- Begin with one observation per confirmed target and a binary catch outcome:

  `logit(P(catch)) = context + QB effect + WR effect`

  Estimate crossed random intercepts: each throw belongs to both players. Partial
  pooling pulls estimates with little information toward the group average.
- Compare context only, context plus QB, context plus WR and both effects.
  Hold context and eligible targets fixed. Check convergence, near-zero variance
  estimates, sensitivity to pooling and the influence of high-volume pairs.
- Test team-season adjustment only if overlap permits distinguishing it from QB.
  Examine a separate specification with depth and separation. Avoid adding
  QB–WR chemistry terms until repeated pairings support estimating them.
- Report predicted catch probability differences for common, supported situations
  with uncertainty. Distinguish estimates for observed WRs from predictions for
  unseen WRs, whose personal effect cannot be learned from training data.

## Evaluation and decision

Produce `qb_wr_connectivity`, `joint_model_comparison` and `wr_effect_summary`.
For known WRs, withhold entire QB pairings using [Plan 5](05_qb_changes.md).
For unseen WRs, use player-disjoint folds and population predictions. Evaluate
calibration and probability error against simpler models.

Retain joint estimates only if they remain stable under link removal and improve
held-out comparisons. Report weak identification explicitly. Pooling cannot create
evidence for separating a QB and WR who only appear together.
