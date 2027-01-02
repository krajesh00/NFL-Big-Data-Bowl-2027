# Q1 Plan — Do braking and reacceleration explain separation beyond traditional Combine measurements?

> Companion to `FINDINGS.md` (repo root once placed). Facts are cited as F1–F7.
> Scope decisions locked with the user on 2026-12-30 are marked **[locked]**.

## 1. Research question
Do braking and reacceleration traits measured in Combine route drills explain
in-game separation **beyond** traditional Combine measurements (40, 10-yd split,
vertical, broad jump, 3-cone, short shuttle, size, `ngs_athleticism_score`)?

Translation chain (both links in v1) **[locked]**:
Combine braking traits → in-game braking traits → context-adjusted separation.

## 2. Cohorts & row filters
- **Cohort** **[locked]**: WRs (`nfl_position == "WR"`) with separation data,
  intersected with players having combine WR-drill tracking (~105 expected;
  verify exact intersection per F7).
- **Outcome rows** **[locked]**: `separation_at_pass_forward` populated;
  `lined_up_position ∈ {WR, SLOT_WR}`; `route_ran ≠ "SCREEN"`;
  `play_nullified_by_penalty == "N"`. Targets and non-targets both included;
  `target` as covariate.
- **Combine rows** **[locked]**: all `SKILL_DRILLS_WR` attempts (GAUNTLET included).
  **All drills with detected breaks form the braking pool**; per-attempt detection
  status is itself a quality signal. SLANT/GO/RED_ZONE_FADE are arcs (F2) and yield
  no breaks — they remain as contrast data only.
- **Joins:** play-level `(game_id, play_id, nfl_id)`; game metadata via `game_id` (F7).

## 3. Feature pipeline
**Break detection (data-driven, per attempt):**
- Smooth speed (`s`, 3-frame) and heading (`dir`, circular mean — 3-frame).
- Derive longitudinal decel from `ds/dt`, never from `a` (F1).
- Turn regions: cumulative heading change over ~1.0 s window > 45° (per-frame
  thresholds fail, F5).
- Plant = speed local minimum within region; require approach speed ≥ threshold,
  decel ≥ 0.75 yd/s, reaccel measurable within 2 s; merge breaks within ~1 s;
  record break count per attempt.
- Normalize drill-name variants (F7). Open: POST_CORNER LEFT/RIGHT asymmetry (F5).

**Per-break traits:** approach speed, speed at plant, speed retained
(plant/approach), peak decel (from `ds/dt`), time from peak decel to reaccel onset,
reaccel slope, exit speed (fixed post-break window), lateral/entry asymmetry across
mirrored attempts.

**Per-attempt z-scoring within drill** before aggregation.

**Player aggregation (v2 requirements):**
- Proper smoothing, tracking-quality filtering, empirical-Bayes shrinkage toward
  drill-level means given unequal attempt counts.
- Reliability protocol: split-half on the refined pipeline; **gate decision deferred
  until v2 measurements exist** (F6). Report attenuation (~√reliability) wherever
  traits are claimed.

## 4. In-game mirror (link 2)
Same detection code path on `game_tracking_202{3,4,5}.csv`, per WR per pass play,
window `ball_snap → pass_forward` / `pass_arrived`, same row filters as outcome rows
(allowed by F3: only the receiver's own movement is needed — no defender positions).
Deliverables:
- (a) Combine braking trait → in-game braking trait (movement-to-movement,
  weakly confounded);
- (b) in-game braking → separation (football relevance).
Windows are shorter and intensity differs from Combine drills — per-context
normalization, not raw comparison.

## 5. Outcome modeling
Mixed model on identical cohorts, escalating:
- **M0:** separation ~ coverage(man/zone) + cushion + route + alignment +
  target + formation + dropback_duration + (1|player)
- **M1:** M0 + traditional combine measurements
- **M2:** M0 + braking traits only
- **M3:** M0 + traditional + braking
**Headline quantity: Δ(M3 − M1)** — does braking add beyond traditional?

Validation:
- Leave-draft-class-out (rotate 2023/2024/2025) + leave-player-out CV.
- Cluster bootstrap over players for CIs. **Row-level CV forbidden** (leaks
  player-level traits).
- Traits enter as player-level covariates; consider errors-in-variables treatment
  given attenuation (F6).
- Man-only separation as pre-planned secondary analysis (zone separation is partly
  scheme/QB-driven).

## 6. Known limitations
- n ≈ 105 players; every claim carries player-clustered uncertainty.
- NGS separation semantics (which defender set) unverifiable — treated as ground
  truth, noted in write-ups.
- Selection/opportunity: only WRs who run routes appear; target volume may
  correlate with both braking skill and defensive attention.
- Combine drills are unopposed — no defender interaction, unlike in-game
  separation.
- Prototype reliability (F6) is the binding constraint on observable signal.

## 7. Execution checklist (ordered)
1. Investigate POST_CORNER LEFT/RIGHT asymmetry (layout? intensity? tracking
   artifact?) → record as new finding.
2. Verify exact WR cohort intersection (players × WR drills × separation rows) →
   finding.
3. Build v2 pipeline (detector refinement, quality filtering, shrinkage);
   measure split-half reliability; set the reliability gate from measurements.
4. Prototype in-game mirror on one season sample → then all seasons.
5. Freeze spec; implement M0→M3 tournament with locked validation.
6. Draft scouting story (what the metric measures, what traditional testing
   misses, who it separates, when not to trust it).

## 8. Decision log
| Date | Decision | Rationale |
|---|---|---|
| 2026-12-30 | WR-only cohort | Cleanest drills and outcomes; homogeneous movement profile |
| 2026-12-30 | Context-adjusted separation, all route snaps (targets and non-targets) | Most data; honest about context |
| 2026-12-30 | Both translation links in v1 | Judges reward translation evidence; sanity-checks trait definition |
| 2026-12-30 | Drop SCREEN routes only | Block-driven separation, not break-driven |
| 2026-12-30 | Data-driven break detection | Drill names unreliable (F2); geometry undocumented |
| 2026-12-30 | Reliability gate deferred to post-v2 | Prototype r = 0.39–0.55 too immature to gate on (F6) |
| 2026-12-30 | Braking pool = all drills with detected breaks | User choice: more data, per-attempt detection quality recorded |
