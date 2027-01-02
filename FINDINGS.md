# FINDINGS — verified data facts (NFL Big Data Bowl 2027, receiver separation lane)

> Living document. Every agent working on analytics in this repo MUST read this file
> before building, and MUST append new verified facts here instead of re-deriving
> them (see `.agents/skills/bdb-findings/SKILL.md`). Facts are cited by ID (F1, F2, …).
> Last verified: 2026-12-31. Raw data files in `data/` are never modified.

## How to use / update
- Before writing any feature, model, or notebook code: read all findings below.
- When you verify a new fact about the data through direct inspection or a
  reproducible script, append it with a new ID, date, and the script/notebook that
  proved it.
- Never delete a finding. If one turns out wrong, mark it `RETRACTED` with the
  evidence and reference it from the new finding.
- Do not move facts from here into analysis code as silent assumptions — cite the ID
  in code comments or notebook markdown.

---

## F1 — `a` is NOT longitudinal acceleration (2026-12-30)
**Scope:** `combine_tracking.csv` (check `game_tracking_*.csv` before assuming otherwise).
The `a` column is the **magnitude of the total acceleration vector**, not signed
acceleration along the motion direction. Evidence: during a CURL_ROUTE_RIGHT decel
into the break, speed drops 6.3 → 2.5 yd/s over ~0.6 s while `a` reads +8.2–8.3
yd/s² (direction change inflates the vector).
**Consequence:** peak decel, reaccel slope, and all longitudinal-phase metrics must be
derived from the speed series (`ds/dt`), never read from `a`. `a` remains usable as a
total-effort / centripetal signal.

## F2 — Combine drill names are unreliable labels for movement content (2026-12-30)
**Scope:** `combine_tracking.csv`, `SKILL_DRILLS_WR` (~1,529 attempts).
Drill names do not guarantee the movement the name implies:
- SLANT_ROUTE_LEFT, GO_ROUTE_RIGHT, RED_ZONE_FADE_RIGHT attempts are continuous
  arcs with **zero deceleration** (example: SLANT attempt with speed monotonically
  rising 0.4 → 9.2 yd/s through a ~40° arc).
- CURL_ROUTE_RIGHT attempts contain genuine plant-and-reaccel cycles (decel
  6.3 → 2.5 yd/s, ~90° heading sweep over ~0.5 s, reaccel to 8.5 yd/s).
**Consequence:** braking-event detection must be movement-based and per-attempt;
drill name is metadata, not ground truth. Attempts with no detected break are still
usable data (arcs, contrast group) but are not braking events.

## F3 — Game tracking contains ONLY the rookie cohort (2026-12-30)
**Scope:** `game_tracking_2023.csv` (sampled 3.7M rows; assume same for 2024/2025
until audited).
Median ~1.6 tracked players per play (interquartile 1–2). Defenders and veteran
teammates are absent.
**Consequence:** receiver–defender distance cannot be recomputed in-game from
tracking. The NGS-provided `separation_at_pass_forward` in `player_play.csv` is the
outcome of record; `cushion` is the pre-snap alignment covariate.

## F4 — In-game separation outcome landscape (2026-12-30)
**Scope:** `player_play.csv`.
- `separation_at_pass_forward` populated on 46,737 rows across **156 players**
  (105 WR, 38 TE, few others); median ~195 rows/player (p25 42, max 1,469).
- Position mix among separation rows: WR 24,612, SLOT_WR 16,369, TE 5,339.
- Coverage split: ZONE 32,340 vs MAN 12,692 — big effect (median separation: man
  1.54 yd, zone 3.13 yd) → context adjustment is mandatory.
- `cushion` populated on 42,920 of 46,737 separation rows.
- Target rows: 9,842 (mean separation 3.71) vs non-target 36,895 (mean 2.96).
- Route counts among separation rows: GO 8,643, HITCH 7,729, CROSS 5,744, IN 4,748,
  OUT 4,550, POST 4,178, CORNER 3,639, SLANT 3,160, FLAT 2,940, SCREEN 1,277.

## F5 — Combine WR drill inventory + prototype break-detection rates (2026-12-30)
**Scope:** `combine_tracking.csv`, `SKILL_DRILLS_WR`; detector v2 prototype
(3-frame speed/heading smoothing; break = speed local minimum within a region of
cumulative heading change > 45° over ~1.0 s, decel ≥ 0.75 yd/s derived from `ds/dt`,
reaccel measurable within 2 s; breaks within ~1 s merged).
- 1,448 analyzable attempts; 669 (46%) contain ≥ 1 detected break.
- Detection rate by drill: SLOT_STRIKE 0.99, CURL 0.92, COMEBACK 0.85, DAGGER 0.84,
  SLOT_SAIL 0.73, GAUNTLET 0.68, CIRCUS 0.35, POST_CORNER_LEFT 0.29,
  SPEED_OUT variants ~0.11–0.18, POST_CORNER_RIGHT 0.04, SLANT/GO/RED_ZONE_FADE/
  OVER_SHOULDER ≈ 0.
- Per-break traits (n=694): median approach speed 7.8 yd/s, speed retained 0.59,
  decel 3.0 yd/s², reaccel slope 1.7 yd/s per 0.5 s — sensible distributions.
- Per-turn heading change is small (~15–20°/frame even in hard cuts): break
  detection requires **cumulative** turning over a window, not per-frame thresholds.
**Open issue (must resolve before trusting POST_CORNER):** LEFT (0.29) vs RIGHT
(0.04) mirror asymmetry — layout, run intensity, or tracking artifact unknown.

## F6 — Prototype split-half reliability of player braking traits (2026-12-30)
Same detector as F5; per-attempt traits z-scored within drill; players with ≥ 6
break attempts (n=48); halves split by attempt parity:
- speed at plant r = +0.55; speed retained +0.51; peak decel +0.44;
  reaccel slope +0.43; exit speed +0.39.
**Consequences:**
- Attenuation: a trait measured at r≈0.5 attenuates any true outcome correlation to
  ~0.7× — reliability is the binding constraint, more than model choice.
- Reliability gate deferred until the v2 pipeline (better smoothing, quality
  filtering, empirical-Bayes shrinkage) is measured with the same protocol.

## F7 — Combine roster/join basics (2026-12-30)
- 510 prospects tracked at the Combine; 107 ran WR skill drills (~14–15 attempts
  each), 42 TE, 122 DB.
- All 156 players with in-game separation were Combine-tracked; 145 ran WR/TE/DB
  skill drills; 106 ran WR drills.
- Drill-name variants exist for the same movement (e.g., `SPEED_OUT_ROUTE_LEFT` and
  `SPEED_OUT_LEFT`) — normalize drill names before grouping.
- Join keys: play-level `(game_id, play_id, nfl_id)`; game metadata via `game_id`;
  `play_id` is unique within a game only. Preserve the
  `visitor_team_win_probility_added` header typo if that column is ever used.

## F8 — Release timing and season mix (2026-12-31)
**Evidence:** `notebooks/data_analysis.py`, “Q1 — What has happened by the throw?”
2023 draft WRs, Q1 §2 filters, `game_tracking_2023.csv` joined to `games.csv`:
7,593 eligible routes; 7,587 matched tracking; 7,557 with unique snap/release and continuous 0.1 s frames
(1,273 PRE, 6,069 REG, 215 POST). Specify season type explicitly before modeling.
Among REG routes (29 WRs), 31.1% passed the notebook braking screen, 11.7%
also turned, 3.3% (198) also regained speed by release (5.0% with looser thresholds).
These are exploratory screen rates, not validated break counts or estimates of skill.

## F9 — `player_play.csv` structure and key integrity (2026-12-31)
**Evidence:** `notebooks/wr_success/wr_success.py`, "Audit data integrity" (§4).
314,197 rows × 64 columns locally (the dictionary's 316,338 does not match). 0 duplicate
`(game_id, play_id, nfl_id)` keys; 1001 unique games (of 1,002 in `games.csv`), 114,954 unique
plays, 497 unique players (of 510). `games.csv` holds 272 REG, 49 PRE and 13 POST games per
season — PRE exists although the dictionary lists REG/POST only (extends F8).

## F10 — WR player-play rows are pass-play-only, never nullified, always route-labelled (2026-12-31)
**Scope:** `player_play.csv` rows for the 106 roster WRs (`players.nfl_position == 'WR'`).
105 WRs have rows (42,806 total). Every WR row has a `pass_result` (C/I/S/R/IN) — WR rows do not
exist for non-pass plays — and `play_nullified_by_penalty == 'N'` (12,490 `'Y'` rows exist for
other positions), so the nullified-play filter is a no-op for WRs. `route_ran` is never missing
(labels: GO, HITCH, CROSS, IN, POST, OUT, CORNER, SLANT, SCREEN, FLAT, WHEEL, ANGLE).
`lined_up_position`: WR 26,859, SLOT_WR 14,692, TE 1,017, RB 197, FB 40, T 1. WRs are always on
the possession team. Season mix: REG 34,889, PRE 6,100, POST 1,817.
**Consequence:** "routes without a recorded route" and "nullified WR plays" are empty sets here;
screens (kept) and non-WR alignment labels (kept, flagged) are the real denominator decisions.

## F11 — Outcome encodings on WR rows (2026-12-31)
**Scope:** `player_play.csv`, WR rows; `target` is a complete boolean (8,093 True).
Reception ≡ `target & rec_yards.notna()` ≡ `pass_result == 'C'` (5,006 rows; incompletions 2,855
`'I'` + 232 `'IN'`). `yards_after_catch` is populated exactly on receptions;
`expected_yards_after_catch` is missing on 330 of 5,006. Two rows with `rec_yards` but no target
flag are lateral plays, not receptions. No touchdown or first-down column exists. Play level:
`expected_points_added` is identical on every row of a play (88,581 REG non-nullified plays, 0
inconsistencies, 0 missing) and no play has two targets.

## F12 — Validated touchdown and first-down proxies (2026-12-31)
**Evidence:** `notebooks/wr_success/wr_success.py`, §4 and `receiving_touchdown`.
Receiving TD = reception whose `play_description` contains "TOUCHDOWN", names the receiver
(last token of `display_name`) and records no FUMBLES/LATERAL: all 418 TOUCHDOWN-described
receptions name the receiver, 1 involves a fumble/lateral and is excluded, 417 flagged, all with
EPA > 0. First down = reception with `rec_yards >= yards_to_go` (touchdowns included): 2,955,
versus 2,972 using play-level `yards_gained`; the 23 disagreements are penalty or lateral yards.

## F13 — Development-sample landscape for the WR value notebook (2026-12-31)
**Scope:** `notebooks/wr_success/wr_success.py`, §7 and §10–§12. Development = 2023–2024 draft
classes; the 2025 class (4,227 REG rows) is held out as final evaluation by user decision.
Development REG rows: 30,662 (59 WRs, all route-labelled), 5,749 targets, 3,637 receptions (57
WRs); 873 screens, 975 non-WR/SLOT_WR alignments; separation populated on 87.6% of routes; 247
receptions lack expected YAC; the busiest quarter of WRs ran 55% of routes. Mean EPA: all
observed pass plays −0.03, WR targets +0.18, completions +0.99, incompletions −1.22, first-down
receptions +1.76, explosive +2.59, touchdowns +2.81.
