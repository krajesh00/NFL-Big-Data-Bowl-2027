# Understanding WR success and offensive value

**Notebook:** `notebooks/data_analysis.py` · **Status:** Proposed exploratory analysis  
**Objective:** Understand which routes are associated with offensive value, which receiver performance measures are repeatable, and how well separation at pass release describes receiver success.

Use NFL game data for this exploration. Defer Combine movement analysis. This plan leaves the locked cohort, outcome and validation decisions in [Q1](Q1_Plan.md) unchanged. See [FINDINGS.md](../FINDINGS.md) for verified data facts.

## Notebook conventions

- Use the active marimo notebook and preserve existing work. Reuse `pd` and `data_dir`. Keep exploratory code in notebook cells.
- Introduce each analysis with a short explanation of the football question and why it matters. Label each DataFrame with what one row represents, its population and its purpose. Show inspectable previews, tables or plots, followed by a short interpretation and caveats.
- Prefer readable pandas transformations. Keep intermediate DataFrames accessible and data preparation separate from plotting.
- Show denominators, missingness, sample sizes and units. Distinguish missing values from true zeros. Keep raw files unchanged.
- Identify development and final evaluation data before inspecting outcomes. Keep final evaluation data untouched during selection. Account for repeated observations within players and shared plays. Report uncertainty and opportunity sensitivity.
- Record verified facts in `FINDINGS.md` with the notebook section as evidence. Keep hypotheses, interpretation and decisions separate from verified facts.

## Phase 1 — Establish the dataset and understand offensive value

### Section 1 — Data foundation

**1. Research introduction · Markdown**  
Explain the difference between team success on a play and an individual receiver's contribution. Introduce opportunity, efficiency and scoring value as separate dimensions of performance.

**2. Load NFL datasets · Python**  
Read relevant columns with pandas. Display dimensions and sample records.

| DataFrame | One row per | Purpose |
|---|---|---|
| `players` | Player | Identify position and draft class |
| `games` | Game | Identify season, week and season type |
| `player_play` | Player on a play | Inspect participation, routes, targets and outcomes |

**3. Understand the unit of observation · Markdown**  
Illustrate a single play with three receivers: A runs a GO, B runs a HITCH and receives the target, and C runs an OUT. All three records may carry the same play EPA. Explain when to count one play, three routes or one target. Use `(game_id, play_id)` for plays and add `nfl_id` for player-play records (F7).

**4. Audit data integrity · Python**  
Build `data_quality_summary`, one row per check. Count unique games, plays and players. Check duplicate keys, missing fields, EPA consistency within plays, targets per play, availability of receiving statistics and coverage by season type. Verify target and completion encodings against actual records.

**5. Define the WR population · Markdown**  
Propose all available WRs in the development sample on valid, non-nullified regular-season plays. Require neither populated separation nor Combine skill-drill participation. Explain the difference from Q1 and the season mix identified in F8. Document how screens, missing route labels and nonstandard alignments enter each denominator.

**6. Construct the WR dataset · Python**  
Join with validated keys. Check that recorded routes support opportunity-based rates before calculating them.

| DataFrame | One row per | Purpose |
|---|---|---|
| `wr_plays` | Eligible WR on a play | Starting population, including plays without a recorded route |
| `wr_routes` | WR with a recorded route on a play | Opportunity denominator |
| `wr_targets` | Targeted WR route | Passing opportunities directed to the receiver |
| `wr_receptions` | Confirmed completed reception | Receiving production and yards after catch |

**7. Population funnel · Python + visualization**  
Build `wr_cohort_summary`, one row per filtering stage and season or draft class. Display observations and unique WRs from participation through routes, targets and receptions. Show first downs and touchdowns as potentially overlapping outcomes. Quantify missingness and uneven opportunity.

### Section 2 — Understanding offensive value

**8. Football metrics primer · Markdown**  
Explain the following with simple examples, including why five yards on third-and-four can be worth more than five yards on third-and-ten.

| Metric | Question |
|---|---|
| Receiving yards | How much yardage did the reception gain? |
| First down | Did the reception sustain the drive? |
| Touchdown | Did the receiver score? |
| Expected points added (EPA) | How much did the play change expected scoring value? |
| Success rate | How often was EPA positive? |
| Win probability added (WPA) | How much did the play change the chance of winning? |
| Yards after catch (YAC) | How much yardage followed the catch? |
| YAC over expected | How much more or less yardage followed the catch than expected? |

Distinguish expected points, receiving touchdown probability and the probability of scoring on a drive. Verify drive coverage before attempting any drive-level estimate.

**9. Engineer play outcome indicators · Python**  
Build `wr_route_outcomes`, one row per recorded route, with reusable fields. Verify direct labels first. Document and validate any necessary proxies; leave unsupported metrics unavailable.

| Field | Proposed definition |
|---|---|
| `is_target` | Pass directed to this WR |
| `is_reception` | Confirmed catch by this WR |
| `is_first_down` | Reception converted the first down or scored a touchdown; label this inclusive definition |
| `is_explosive` | Reception gained at least 20 yards |
| `is_touchdown` | Confirmed receiving touchdown |
| `positive_epa` | Observed play EPA above zero |
| `target_epa` | Play EPA on a confirmed target, zero on a confirmed non-target, missing when attribution or required EPA is unknown |
| `yac_over_expected` | Observed YAC minus expected YAC on eligible receptions |

Target EPA describes the value of plays directed to the receiver. It cannot isolate individual credit or off-ball contributions.

**10. Explore EPA distributions · Python + visualization**  
Build `epa_distribution_summary`, one row per outcome group. Compare unique observed passing plays, WR targets, completions, incompletions, first-down receptions, explosive receptions and touchdowns. Plot distributions with mean and median markers. Explain overlapping groups and the limits of the observed play population.

**11. Are yards and EPA telling us the same thing? · Python + visualization**  
Build `yards_epa_summary`, one row per receiving-yardage bucket and down. Plot receiving yards versus EPA by down, mean EPA by bucket and distributions for similar gains. Show actual plays with comparable gains and different EPA.

**12. Opportunity and efficiency · Markdown**  
Explain the decomposition on consistent route, target and reception populations with nonzero denominators:

```text
Yards per route run (YPRR)
  = targets per route × receptions per target × yards per reception
```

Discuss how two receivers can produce similar yardage through different combinations of opportunity, conversion and gain. Review Phase 1 findings before continuing.

## Phase 2 — Route productivity and situational value

### Section 3 — Route-level performance

**13. Understand the route tree · Markdown + diagram**  
Draw a schematic from the receiver's perspective. Explain that route labels describe assignments and may cover multiple movement patterns.

| Route | Typical movement |
|---|---|
| GO | Run vertically downfield |
| HITCH | Run forward, stop and turn back toward the quarterback |
| SLANT | Cut diagonally toward the middle |
| IN | Break toward the middle of the field |
| OUT | Break toward the sideline |
| POST | Break diagonally toward the goalpost |
| CORNER | Break diagonally toward the corner of the field |
| CROSS | Travel across the field |
| FLAT | Move into the shallow outside area |
| SCREEN | Receive a short pass, often behind blockers |

**14. Route frequency and opportunity · Python + visualization**  
Build `route_opportunity`, one row per route type. Show routes, unique WRs, share of recorded routes, targets, targets per route, receptions and receptions per target. Compare frequency, target rate and catch rate with horizontal bar charts.

**15. Route productivity · Python**  
Build `route_productivity`, one row per route type. Calculate yards per route, target and reception; first downs, touchdowns and explosive receptions per route; and mean YAC and YAC over expected per eligible reception. Show eligible counts for each metric.

**16. Route scoring value · Python**  
Build `route_value`, one row per route type. Compare mean and median EPA per target, target EPA per route, positive EPA rate among targets, positive EPA targets per route and total target EPA. Explain how target frequency affects the per-route measures and why crediting every receiver with the entire play's EPA would double-count value.

**17. Which routes are most valuable? · Python + visualization**  
Join the previous tables into `route_summary`, one row per route type. Plot target rate on the horizontal axis and EPA per target on the vertical axis. Size bubbles by route volume and label or color by route type. Interpret frequent versus infrequent opportunities alongside their average payoff.

**18. Route performance scorecard · Python + visualization**  
Compare target rate, catch rate, YPRR, first-down rate, explosive rate, EPA per target, target EPA per route and YAC over expected in a heatmap. Standardize colors within each metric and retain actual values. Show player-clustered uncertainty for principal comparisons and discuss shared-play dependence.

### Section 4 — Situational performance

**19. Why context matters · Markdown**  
Explain man versus zone coverage, down and distance, field position, the red zone and slot versus outside alignment. Show why route selection in different situations can distort raw comparisons.

**20. Engineer contextual features · Python**  
Build `wr_context`, one row per route with verified context fields. Preserve unknown categories and check field orientation before deriving distance to the goal line.

| Feature | Proposed groups |
|---|---|
| Coverage | Man, zone, other or unknown |
| Alignment | Outside WR, slot, other or unknown |
| Down | 1st, 2nd, 3rd, 4th |
| Yards to go | 1–3, 4–6, 7–10, 11+; flag exceptions |
| Field position | Own territory, opponent territory outside the red zone, red zone; document midfield handling |
| Season and draft class | Available development seasons and classes |

**21. Route performance by coverage · Python + visualization**  
Build `route_coverage_summary`, one row per route type and coverage. Compare EPA per target, target rate and YPRR across man and zone. Display support counts and flag sparse combinations.

**22. Route performance by down and distance · Python + visualization**  
Build `route_situation_summary`, one row per route type, down and distance band. Investigate third-down conversions, early-down explosive gains, short-yardage productivity and long-yardage positive EPA.

**23. Field position and scoring opportunities · Python + visualization**  
Build `route_field_position_summary`, one row per route type and field zone. Compare usage, target rate, touchdown rate per target and per route, EPA per target and first-down conversion. Keep receiving touchdown rates separate from drive-level scoring probability.

## Phase 3 — Player performance and metric reliability

### Section 5 — What distinguishes productive receivers?

**24. Individual performance metrics · Markdown**  
Contrast a receiver with 800 yards on 500 routes (1.60 YPRR) and one with 500 yards on 200 routes (2.50 YPRR). Explain why total production, opportunity volume and efficiency each matter.

**25. Build receiver performance tables · Python**  
Aggregate counts before calculating rates. Include opportunity, production, scoring value and context.

| DataFrame | One row per | Purpose |
|---|---|---|
| `wr_game_summary` | WR and game | Game-to-game variation and split-half analysis |
| `wr_season_summary` | WR and season | Year-to-year comparisons |
| `wr_player_summary` | WR across observed seasons | Overall receiver performance |
| `wr_route_summary` | WR and route type | Route-specific performance and usage |

**26. Opportunity distribution · Python + visualization**  
Build `wr_opportunity_summary`, one row per opportunity measure and cohort. Plot routes, targets, games and seasons per WR, draft-class differences and concentration among high-volume players. Use these distributions to propose minimum samples and sensitivity checks.

**27. What drives receiving productivity? · Python + visualization**  
Plot YPRR against target rate, catch rate, yards per reception and YAC over expected. Compare first downs per route with target EPA per route. Size points by opportunity volume. Identify mathematical relationships introduced by shared components or denominators.

**28. Relationships between performance metrics · Python + visualization**  
Build `wr_metric_correlations` and `wr_metric_sample_sizes`, metric-by-metric tables containing Pearson and Spearman associations and the corresponding player counts. Use heatmaps to identify redundancy, distinct dimensions and potential volume effects.

**29. Which metrics are repeatable? · Markdown**  
Explain why a metric can describe past performance yet be difficult to predict from prospect data. Use receiving touchdowns as an example of a rare event with few opportunities.

**30. Performance metric reliability · Python + visualization**  
Build `wr_metric_reliability`, one row per metric, reliability method and eligibility threshold. Repeat game-level split halves within WRs using fixed seeds. Compare adjacent seasons where available. Report sensitivity to route and target counts, eligible WRs, player-bootstrap intervals and differences in playing opportunity. Plot estimates with uncertainty.

## Phase 4 — Evaluate separation

### Section 6 — Does separation translate into offensive value?

**31. What separation measures · Markdown**  
Explain the release-time snapshot, coverage differences and effects of route design and quarterback timing. A throw can precede the receiver's cut. Full defender paths are unavailable for measuring the gap created through a cut. Reference F3, F4 and F8, distinguishing the exploratory timing screen from validated movement detection.

**32. Separation availability and selection · Python**  
Start from all eligible recorded routes so missing separation remains visible.

| DataFrame | One row per | Purpose |
|---|---|---|
| `wr_separation` | Route with valid separation | Analyze observed release-time gaps |
| `separation_coverage_summary` | Route, coverage, season or WR grouping | Measure availability and missingness |
| `separation_selection_summary` | Availability group and comparison stratum | Compare opportunity, context and outcomes with and without separation |

**33. Separation and target probability · Python + visualization**  
Build `separation_target_summary`, one row per separation interval and coverage group. Show routes, target rate, receptions per route, average gap and coverage mix. Plot target probability separately for man and zone. Discuss how the quarterback's choice and timing complicate interpretation.

**34. Separation and production · Python + visualization**  
Build `separation_value_summary`, one row per separation interval and comparison group. Compare catch rate, yards per target, first-down and explosive rates, EPA per target and target EPA per route. Show overall, route-specific and coverage-specific relationships.

**35. Is separation a repeatable receiver trait? · Python + visualization**  
Build `wr_separation_summary`, one row per WR. Compare mean and median gaps, man versus zone and targeted versus non-targeted routes. Estimate separation relative to comparable situations using a simple context-only baseline with player-disjoint predictions. Document covariates, missingness and timing. Evaluate split-half reliability.

**36. Receiver separation and receiver success · Python + visualization**  
Build `separation_performance_relationships`, one row per separation measure, performance metric and coverage group. Compare raw and adjusted separation with target rate, YPRR, first downs per route, target EPA per route and explosive reception rate. Report uncertainty, opportunity sensitivity and differences between man and zone on comparable cohorts.

## Phase 5 — Synthesis and outcome selection

### Section 7 — What should we measure?

**37. Success metric evaluation scorecard · Python**  
Build `metric_evaluation`, one row per candidate outcome. Populate measured results separately from qualitative judgments about context and attribution.

| Metric | Availability | Reliability | Scoring relevance | Context dependence | Individual attribution |
|---|---|---|---|---|---|
| Separation | TBD | TBD | TBD | TBD | TBD |
| Target rate | TBD | TBD | TBD | TBD | TBD |
| Catch rate | TBD | TBD | TBD | TBD | TBD |
| YPRR | TBD | TBD | TBD | TBD | TBD |
| First downs per route | TBD | TBD | TBD | TBD | TBD |
| Target EPA per route | TBD | TBD | TBD | TBD | TBD |
| Explosive reception rate | TBD | TBD | TBD | TBD | TBD |
| YAC over expected | TBD | TBD | TBD | TBD | TBD |

**38. Conclusions and decisions · Markdown**  
Summarize limitations, negative results and unresolved issues. Answer:

1. Which routes are associated with the greatest offensive value?
2. Which receiver performance metrics best capture that value?
3. Which metrics demonstrate meaningful player-level consistency?
4. How useful is separation as a measure of individual receiver success?
5. Should separation remain the primary Q1 outcome, become an intermediate metric or be deprioritized?

## Execution checkpoints

| Phase | Cells | Review before moving on |
|---|---|---|
| 1 | 1–12 | Confirm the cohort, route denominators, available outcomes and EPA interpretation |
| 2 | 13–23 | Review route productivity, situational differences and sparse groups |
| 3 | 24–30 | Review player opportunity, metric overlap and reliability |
| 4 | 31–36 | Assess evidence for separation, including timing and selection limits |
| 5 | 37–38 | Recommend an outcome and discuss any changes to Q1 before adopting them |

Begin with Phase 1 and review the audit together. Revise later analyses if the available data cannot support their proposed measures.
