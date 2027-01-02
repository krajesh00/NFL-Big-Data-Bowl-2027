# 3. Estimate expected performance for comparable opportunities

**Question:** Does knowing the QB improve estimates of what happens on a route
after accounting for role, defense and game situation?

**Hypothesis:** QB identity adds information beyond context for catch probability.
Its contribution to target probability and other outcomes may differ.

**Inputs:** [Phase 1B](README.md), `wr_qb_routes`, verified WR_VALUE §20 context,
and the [same-QB benchmark](02_same_qb.md). Extends §§20, 25–30 and 35.

## Steps

1. Build `wr_model_eligibility` with one row per route. Preserve screens and unusual
   alignments as flags. Audit missing depth, coverage, cushion, field orientation,
   timing and QB identity. Do not infer no pressure from missing prospect records.
2. Start with simple logistic regressions for binary outcomes and linear regressions
   for continuous outcomes. Add complexity only after evaluating the baseline.

   | Outcome | Denominator | Interpretation |
   |---|---|---|
   | Target | All eligible routes, including sacks and scrambles | Opportunity earned in the observed offense |
   | Catch (primary) | Confirmed targets | Conversion given a target |
   | Receiving yards | Targets; zero on verified failures | Production per opportunity |
   | First down including TD | Targets | Conversion value using §6 proxy |
   | EPA | Targets | Team value when targeted |

3. Compare context alone with context plus QB on the same rows. Start with route,
   alignment, motion, coverage, down, distance, field position and season.
   Compare team-season as a separate benchmark. Use training-only regularization
   for sparse QB estimates. Flag unseen QBs and report context-only fallback results
   separately from supported QB predictions.
4. Estimate two receiving specifications. The broader one retains the contribution
   of getting open. The execution analysis additionally conditions on observed
   separation and pass depth. Never use actual pass depth to predict who was
   targeted: on an untargeted route it describes someone else's throw.
5. Generate out-of-fold expectations for held-out WRs using the [shared rules](README.md).
   Exclude WR identity from the baseline. Average observed minus predicted outcomes
   per WR on the correct denominator. Express catch differences in percentage
   points, yards in yards per target and EPA in points per target.

## Evaluation and decision

Build `wr_expected_outcomes` at route level and `wr_adjusted_summary` by WR.
Compare calibration and Brier score (mean squared probability error) for binary
outcomes, and mean absolute error for continuous outcomes. Show uncertainty,
sample coverage and [cross-QB transfer](05_qb_changes.md).

Retain QB adjustment if it improves held-out estimates and supports useful WR
comparisons. Record inconclusive or negative results. Residuals still include
unmeasured throw quality, selection and defensive effects; they cannot identify drops.
