import marimo

__generated_with = "0.26.1"
app = marimo.App(width="medium")


@app.cell
def _():
    import marimo as mo
    from pathlib import Path

    return Path, mo


@app.cell
def _():
    import altair as alt
    import numpy as np
    import pandas as pd

    return alt, np, pd


@app.cell
def _(Path):
    # notebooks/wr_success/wr_success.py -> two levels up is the project root
    project_root = Path(__file__).resolve().parents[2]
    data_dir = project_root / "data"
    return data_dir, project_root


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    # WR success and offensive value — Phase 1

    Implements Phase 1 (cells 1–12) of `plan/WR_VALUE.md`: build the receiver-level dataset,
    audit how outcomes are encoded, and describe how yards, first downs, touchdowns and EPA
    relate on real plays. Verified data facts are cited as `F#` from `FINDINGS.md`. The Q1
    cohort and outcome stay as locked in `plan/Q1_Plan.md`; this notebook widens the lens from
    separation to offensive value.

    ## 1. Research introduction

    A play has one outcome for the team, but eleven players contribute to it. On a 3rd-and-7
    slant that gains twelve yards, the quarterback, the receiver and the play caller all get
    credit for the same first down. **Team success on the play** — did the offense move the
    chains, score, or avoid a loss — is shared by everyone on the field. An **individual
    receiver's contribution** is harder to isolate: the same route can be open or blanketed
    depending on the defensive call, the quarterback's decision and the timing of the throw.

    Three dimensions keep those ideas apart:

    - **Opportunity** — how often the receiver is on the field for a pass, runs a route, and is
      thrown the ball. Volume is mostly handed out by coaches, formations and game script.
    - **Efficiency** — what the receiver produces per opportunity: catch rate, yards per route,
      yards after the catch.
    - **Scoring value** — how the play changed the team's expected points (EPA) or win
      probability (WPA). These are *play-level* quantities; assigning them to one receiver is
      an approximation that this notebook makes explicit.

    **Research log**

    - **Question / hypothesis:** Receiver success has separable opportunity, efficiency and
      scoring-value dimensions. Yards and EPA will disagree in predictable situations (down and
      distance), so neither alone defines a "successful" route.
    - **Cohort and exclusions:** All roster WRs on regular-season, non-nullified plays.
      Development sample = 2023 and 2024 draft classes; the 2025 class is reserved as final
      evaluation data and its outcomes are not inspected in Phase 1. Screens, non-standard
      alignments and pre-season/playoff rows are handled as documented in §5 and §7.
    - **Features and target:** Phase 1 is descriptive — no model. Candidate outcomes are
      engineered in §9 and evaluated in Phase 5.
    - **Validation:** Repeated routes within players and shared plays are tracked through
      unique-player and unique-play counts throughout; uncertainty intervals arrive in Phase 3.
    - **Results, limitations, and next decision:** Summarized at the Phase 1 checkpoint in §12
      and reviewed before Phase 2 starts.
    """)


@app.cell
def _(data_dir, mo, pd):
    # Keys follow F7: play-level (game_id, play_id, nfl_id); game metadata via game_id.
    player_play_cols = [
        'game_id', 'play_id', 'nfl_id', 'team_abbr', 'possession_team', 'lined_up_position',
        'play_description', 'quarter', 'down', 'yards_to_go', 'yardline_side', 'yardline_number',
        'expected_points_added', 'expected_points', 'home_team_win_probability_added',
        'visitor_team_win_probility_added',  # header typo preserved (F7)
        'offense_formation', 'receiver_alignment', 'pass_result', 'pass_length',
        'play_nullified_by_penalty', 'penalty_yards', 'pre_penalty_yards_gained', 'yards_gained',
        'team_coverage_man_zone', 'team_coverage_type', 'in_motion_at_ball_snap',
        'target', 'rec_yards', 'yards_after_catch', 'expected_yards_after_catch',
        'route_ran', 'separation_at_pass_forward', 'cushion',
    ]
    players = pd.read_csv(
        data_dir / 'players.csv',
        usecols=['nfl_id', 'display_name', 'draft_year', 'nfl_position', 'draft_round'])
    games = pd.read_csv(
        data_dir / 'games.csv',
        usecols=['game_id', 'season', 'season_type', 'week', 'home_team_abbr', 'visitor_team_abbr'])
    player_play = pd.read_csv(
        data_dir / 'player_play.csv', usecols=player_play_cols, low_memory=False)

    # One row per dataset: what it represents, how big it is, and why it is loaded.
    _overview = pd.DataFrame([
        {'dataframe': 'players', 'one_row_per': 'Player', 'rows': len(players),
         'columns': players.shape[1], 'purpose': 'Identify position and draft class'},
        {'dataframe': 'games', 'one_row_per': 'Game', 'rows': len(games),
         'columns': games.shape[1], 'purpose': 'Identify season, week and season type'},
        {'dataframe': 'player_play', 'one_row_per': 'Player on a play', 'rows': len(player_play),
         'columns': player_play.shape[1],
         'purpose': 'Inspect participation, routes, targets and outcomes'},
    ])
    mo.vstack([
        mo.md("**Datasets** — relevant columns only are read from `player_play`"),
        mo.ui.table(_overview, pagination=False),
        mo.md("`players` sample"),
        mo.ui.table(players.head(3)),
        mo.md("`games` sample"),
        mo.ui.table(games.head(3)),
        mo.md("`player_play` sample"),
        mo.ui.table(player_play.head(5)),
    ])
    return games, player_play, players


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## 3. Understand the unit of observation

    `player_play` has one row per **player on a play**, not one row per play. Imagine one pass
    play with three receivers:

    | Receiver | Route | Targeted? | Outcome | `expected_points_added` on the row |
    |---|---|---|---|---|
    | A | GO | No | — | +0.8 |
    | B | HITCH | **Yes** | Catch, 6 yards, first down | +0.8 |
    | C | OUT | No | — | +0.8 |

    All three rows carry the **same play-level EPA**, because EPA describes what happened to the
    team on that play, not what each player did. Counting A, B and C as three "+0.8 EPA routes"
    would triple-count one play's value.

    Decide the unit before counting:

    - **One play** — use `(game_id, play_id)`. De-duplicate to one row per play before averaging
      any play-level value such as EPA, win probability added or `yards_gained` (F7: `play_id` is
      unique only within a game).
    - **Three routes** — use `(game_id, play_id, nfl_id)`. Each row is one receiver's route on
      that play; this is the denominator for *opportunity* ("how many routes did this receiver
      get to run?").
    - **One target** — the single row where `target == True`. Plays have at most one target
      (verified in §4); this is the denominator for *efficiency* per passing opportunity.

    Throughout, `wr_routes` counts opportunities, `wr_targets` counts plays directed to the
    receiver, and `wr_receptions` counts catches. Play-level EPA is only ever averaged on a
    de-duplicated set of plays or attached to the one targeted receiver.
    """)


@app.cell
def _(pd):
    def receiving_touchdown(descriptions, last_names):
        """Proxy for a receiving touchdown (no touchdown column exists in the source data).

        The play description announces a TOUCHDOWN, names this receiver, and records neither a
        fumble nor a lateral — either would credit the score to another player. Validated in the
        data audit (§4) against name matching and EPA.
        """
        _desc = descriptions.fillna('').str.upper()
        _named = pd.Series([str(n).upper() in d for n, d in zip(last_names, _desc)], index=_desc.index)
        return _named & _desc.str.contains('TOUCHDOWN') & ~_desc.str.contains('FUMBLES|LATERAL', regex=True)

    return receiving_touchdown


@app.cell
def _(games, mo, pd, player_play, players, receiving_touchdown):
    play_keys = ['game_id', 'play_id']
    player_play_keys = play_keys + ['nfl_id']
    wr_ids = players.loc[players.nfl_position.eq('WR'), 'nfl_id']

    # WR rows for the encoding checks (all season types, both splits — integrity only, no outcomes compared).
    _wr = (player_play.loc[player_play.nfl_id.isin(wr_ids)]
           .merge(games[['game_id', 'season_type']], on='game_id', how='left', validate='many_to_one')
           .merge(players[['nfl_id', 'display_name']], on='nfl_id', how='left', validate='many_to_one'))
    _wr_targets = _wr.loc[_wr.target.eq(True)]
    _with = _wr_targets.loc[_wr_targets.rec_yards.notna()]
    _without = _wr_targets.loc[_wr_targets.rec_yards.isna()]

    # Regular-season non-nullified plays across all positions, for the play-level checks.
    _reg = player_play.merge(games[['game_id', 'season_type']], on='game_id', validate='many_to_one')
    _reg = _reg.loc[_reg.season_type.eq('REG') & _reg.play_nullified_by_penalty.eq('N')]
    _plays = _reg.groupby(play_keys)
    _targets_per_play = _plays.target.sum()

    _rows = []

    def _add(check, scope, observed, expected, ok=None):
        _rows.append({'check': check, 'scope': scope, 'observed': observed, 'expected': expected,
                      'status': {True: 'ok', False: 'review', None: 'info'}[ok]})

    _add('Rows equal unique players', 'players.csv',
         f"{len(players):,} rows, {players.nfl_id.nunique():,} unique nfl_id", 'one row per player',
         len(players) == players.nfl_id.nunique())
    _add('Rows equal unique games', 'games.csv',
         f"{len(games):,} rows, {games.game_id.nunique():,} unique game_id", 'one row per game',
         len(games) == games.game_id.nunique())
    _add('No duplicate player-play keys', 'player_play.csv',
         f"{player_play.duplicated(player_play_keys).sum():,} duplicates of (game_id, play_id, nfl_id)", '0',
         player_play.duplicated(player_play_keys).sum() == 0)
    _add('Unique games / plays / players', 'player_play.csv',
         f"{player_play.game_id.nunique():,} / {player_play.groupby(play_keys).ngroups:,} / {player_play.nfl_id.nunique():,}",
         'games ≤ games.csv rows', player_play.game_id.nunique() <= len(games))
    _add('Every game_id is in games.csv', 'player_play.csv',
         f"{(~player_play.game_id.isin(games.game_id)).sum():,} unmatched rows", '0',
         bool(player_play.game_id.isin(games.game_id).all()))
    _add('Every nfl_id is in players.csv', 'player_play.csv',
         f"{(~player_play.nfl_id.isin(players.nfl_id)).sum():,} unmatched rows", '0',
         bool(player_play.nfl_id.isin(players.nfl_id).all()))
    _add('Roster WRs with at least one player-play row', 'players.csv ∩ player_play.csv',
         f"{_wr.nfl_id.nunique()} of {len(wr_ids)} roster WRs appear",
         'WRs without rows have no observed participation')
    _add('Season types present', 'WR rows, all seasons',
         ', '.join(f"{k} {v:,}" for k, v in _wr.season_type.value_counts().items()),
         'PRE games exist although the dictionary lists REG/POST only (F8)')
    _add('Nullified plays', 'all rows vs WR rows',
         f"{player_play.play_nullified_by_penalty.eq('Y').sum():,} rows are 'Y' overall; "
         f"{_wr.play_nullified_by_penalty.eq('Y').sum():,} among WR rows",
         'WR rows are never nullified, so the filter is a no-op for WRs',
         int(_wr.play_nullified_by_penalty.eq('Y').sum()) == 0)
    _add('Missing pass_result', 'all rows vs WR rows',
         f"{player_play.pass_result.isna().sum():,} overall; {_wr.pass_result.isna().sum():,} among WR rows",
         'WR rows appear only on pass plays (C/I/S/R/IN)')
    _add('WR lined up on defense', 'WR rows',
         f"{(_wr.team_abbr != _wr.possession_team).sum():,} rows with team_abbr ≠ possession_team", '0',
         int((_wr.team_abbr != _wr.possession_team).sum()) == 0)
    _add('Missing route labels', 'WR rows',
         f"{_wr.route_ran.isna().sum():,} missing; {_wr.route_ran.nunique()} distinct labels",
         'the plan assumed some routes would be unlabelled — none are')
    _add('Alignment positions', 'WR rows',
         ', '.join(f"{k} {v:,}" for k, v in _wr.lined_up_position.value_counts().items()),
         'WR and SLOT_WR are standard; other labels are flagged, not dropped')
    _add('Missing target flag', 'WR rows',
         f"{_wr.target.isna().sum():,} missing; dtype {_wr.target.dtype}", '0',
         int(_wr.target.isna().sum()) == 0)
    _add('Target → reception encoding', 'WR targets',
         f"{len(_with):,} targets with rec_yards (pass_result {_with.pass_result.value_counts().to_dict()}); "
         f"{len(_without):,} without (pass_result {_without.pass_result.value_counts().to_dict()})",
         'rec_yards populated ⇔ pass_result == C',
         bool(_with.pass_result.eq('C').all()) and bool(_without.pass_result.isin(['I', 'IN']).all()))
    _lateral = _wr.loc[_wr.rec_yards.notna() & ~_wr.target.eq(True)]
    _add('Receiving yards without a target flag', 'WR rows',
         f"{len(_lateral):,} rows: " + '; '.join(_lateral.play_description.str.slice(0, 60).tolist()),
         'inspect: these are lateral plays, not catches by the targeted receiver')
    _add('yards_after_catch populated ⇔ reception', 'WR targets',
         f"{_with.yards_after_catch.isna().sum() + _without.yards_after_catch.notna().sum():,} mismatches", '0',
         int(_with.yards_after_catch.isna().sum()) == 0 and int(_without.yards_after_catch.notna().sum()) == 0)
    _add('expected_yards_after_catch missing on receptions', 'WR receptions',
         f"{_with.expected_yards_after_catch.isna().sum():,} of {len(_with):,}",
         'yac_over_expected is missing on these receptions')
    _add('EPA constant within a play', 'REG non-nullified plays, all positions',
         f"{(_plays.expected_points_added.nunique() > 1).sum():,} of {_plays.ngroups:,} plays with more than one value",
         '0', int((_plays.expected_points_added.nunique() > 1).sum()) == 0)
    _add('EPA missing', 'REG non-nullified plays, all positions',
         f"{_plays.expected_points_added.count().eq(0).sum():,} plays without EPA", '0',
         int(_plays.expected_points_added.count().eq(0).sum()) == 0)
    _add('Targets per play', 'REG non-nullified plays, all positions',
         f"maximum {int(_targets_per_play.max())}; {int((_targets_per_play >= 2).sum()):,} plays with two or more targets",
         'at most one target per play', int(_targets_per_play.max()) == 1)
    _add('Missing down / yards_to_go', 'WR rows',
         f"{_wr.down.isna().sum():,} / {_wr.yards_to_go.isna().sum():,}", '0',
         int(_wr.down.isna().sum()) == 0 and int(_wr.yards_to_go.isna().sum()) == 0)
    _add('Missing win-probability columns', 'WR rows',
         f"{_wr.home_team_win_probability_added.isna().sum():,} / {_wr.visitor_team_win_probility_added.isna().sum():,}",
         '0 (typo in the visitor column name is preserved, F7)',
         int(_wr.home_team_win_probability_added.isna().sum()) == 0
         and int(_wr.visitor_team_win_probility_added.isna().sum()) == 0)
    _add('Missing coverage label', 'WR rows',
         f"{_wr.team_coverage_man_zone.isna().sum():,} of {len(_wr):,}",
         'kept as an unknown category in Phase 2')
    _add('Separation at pass forward available', 'WR rows',
         f"{_wr.separation_at_pass_forward.notna().sum():,} of {len(_wr):,} rows "
         f"({_wr.separation_at_pass_forward.notna().mean():.1%})",
         'not required for this cohort (Q1 requires it, F4)')

    # Touchdown proxy: every TOUCHDOWN play should name the receiver, and every flagged play should have positive EPA.
    _last = _with.display_name.str.split().str[-1]
    _desc = _with.play_description
    _td = receiving_touchdown(_desc, _last)
    _td_plays = _desc.str.upper().str.contains('TOUCHDOWN')
    _named = pd.Series([str(n).upper() in d.upper() for n, d in zip(_last, _desc.fillna(''))], index=_desc.index)
    _td_fumble_or_lateral = _td_plays & _desc.str.upper().str.contains('FUMBLES|LATERAL')
    _add('Touchdown proxy (TOUCHDOWN + named + no fumble/lateral)', 'WR receptions',
         f"{int(_td_plays.sum()):,} receptions on TOUCHDOWN plays; {int(_named[_td_plays].sum()):,} name the receiver; "
         f"{int(_td_fumble_or_lateral.sum()):,} TOUCHDOWN plays involve a fumble or lateral (excluded); "
         f"{int(_td.sum()):,} pass the proxy; {int((_with.expected_points_added[_td] <= 0).sum()):,} flagged plays have EPA ≤ 0",
         'every TOUCHDOWN play names the receiver; every flagged play has EPA > 0',
         bool(_named[_td_plays].all()) and bool((_with.expected_points_added[_td] > 0).all()))

    # First-down proxy: receiving yards versus play-level yards_gained disagree only on penalty or lateral yards.
    _fd_rec = _with.rec_yards.ge(_with.yards_to_go)
    _fd_play = _with.yards_gained.ge(_with.yards_to_go)
    _add('First-down proxy (rec_yards ≥ yards_to_go, touchdowns included)', 'WR receptions',
         f"{int(_fd_rec.sum()):,} by receiving yards; {int(_fd_play.sum()):,} by play yards_gained; "
         f"{int((_fd_rec != _fd_play).sum()):,} disagree (penalty or lateral yards)",
         'the receiving-yards version is used; disagreements are documented')

    data_quality_summary = pd.DataFrame(_rows)
    mo.ui.table(data_quality_summary, pagination=False)
    return data_quality_summary, play_keys, player_play_keys, wr_ids


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## 5. Define the WR population

    **Proposed cohort:** every roster WR (`nfl_position == 'WR'` in `players.csv`) on
    **regular-season** (`season_type == 'REG'`), **non-nullified** (`play_nullified_by_penalty == 'N'`)
    plays, restricted to the **development sample** (2023 and 2024 draft classes). The 2025 draft
    class is tagged `final_evaluation` and set aside before any outcome is inspected; §7 counts
    it so the size of the hold-out stays visible.

    **How this differs from Q1** (`plan/Q1_Plan.md`):

    | Choice | Q1 (locked) | This notebook | Why |
    |---|---|---|---|
    | Players | WRs who ran Combine WR drills | All roster WRs with game rows | Separation is not required here, so the Combine restriction would only shrink the sample |
    | Outcome rows | `separation_at_pass_forward` populated | No separation requirement | Separation is one candidate outcome among several, not the lens |
    | Alignment | `lined_up_position ∈ {WR, SLOT_WR}` | All alignments, flagged | WRs sometimes line up at TE/RB/FB; dropping those rows silently would hide slot and motion usage |
    | Screens | Excluded | **Kept**, flagged with `is_screen` | Screens are real opportunities whose value comes from blocking and running after the catch, not from beating a defender; Q1 dropped them because screen separation is block-driven |
    | Seasons | 2023 tracking, all season types | Regular season only | Pre-season and playoff games exist (F8); the challenge is about regular-season performance |
    | Development data | 2023 draft class | 2023 + 2024 draft classes | Keeps a whole class untouched for final evaluation |

    **How each denominator handles the edge cases**

    - **Screens** stay in `wr_routes` and `wr_targets` with `is_screen = True`; report them
      separately wherever route type matters.
    - **Missing route labels:** none exist for WRs — every WR row carries a `route_ran` (§4), so
      `wr_routes` equals `wr_plays`. The filter is kept so the step stays explicit if the data
      change.
    - **Non-standard alignments** (`lined_up_position` outside WR/SLOT_WR) stay in every
      denominator with `is_standard_alignment = False`.
    - **Pre-season and playoff** rows are removed before any rate is computed; §7 shows how many
      rows each filter removes.
    """)


@app.cell
def _(games, mo, np, pd, player_play, players, play_keys, receiving_touchdown, wr_ids):
    # Development vs final evaluation: whole draft classes, so no player spans both groups.
    dev_draft_years = [2023, 2024]
    standard_wr_alignments = ['WR', 'SLOT_WR']

    wr_all = (player_play.loc[player_play.nfl_id.isin(wr_ids)]
              .merge(players[['nfl_id', 'display_name', 'draft_year', 'draft_round']],
                     on='nfl_id', validate='many_to_one')
              .merge(games[['game_id', 'season', 'season_type', 'week']], on='game_id', validate='many_to_one'))
    wr_all['sample_split'] = np.where(wr_all.draft_year.isin(dev_draft_years), 'development', 'final_evaluation')
    # Direct labels verified in §4: target is a complete boolean; rec_yards is populated exactly on completions.
    wr_all['is_target'] = wr_all.target.eq(True)
    wr_all['is_reception'] = wr_all.is_target & wr_all.rec_yards.notna()
    # Proxies validated in §4.
    wr_all['is_touchdown'] = wr_all.is_reception & receiving_touchdown(
        wr_all.play_description, wr_all.display_name.str.split().str[-1])
    wr_all['is_first_down'] = wr_all.is_reception & (wr_all.rec_yards.ge(wr_all.yards_to_go) | wr_all.is_touchdown)  # inclusive: touchdowns count
    wr_all['is_screen'] = wr_all.route_ran.eq('SCREEN')
    wr_all['is_standard_alignment'] = wr_all.lined_up_position.isin(standard_wr_alignments)

    _is_play = (wr_all.season_type.eq('REG') & wr_all.play_nullified_by_penalty.eq('N')
                & wr_all.sample_split.eq('development'))
    wr_plays = wr_all.loc[_is_play].copy()  # starting population, routes or not
    wr_routes = wr_plays.loc[wr_plays.route_ran.notna()].copy()  # opportunity denominator
    wr_targets = wr_routes.loc[wr_routes.is_target].copy()  # passing opportunities directed to the receiver
    wr_receptions = wr_targets.loc[wr_targets.is_reception].copy()  # receiving production

    def _layer(name, frame, one_row_per):
        return {'dataframe': name, 'one_row_per': one_row_per, 'rows': len(frame),
                'unique_wrs': frame.nfl_id.nunique(), 'unique_plays': frame.groupby(play_keys).ngroups,
                'unique_games': frame.game_id.nunique()}

    _layers = pd.DataFrame([
        _layer('wr_all', wr_all, 'WR player-play row (all season types, both splits)'),
        _layer('wr_plays', wr_plays, 'Eligible WR on a development regular-season play'),
        _layer('wr_routes', wr_routes, 'WR with a recorded route on a play'),
        _layer('wr_targets', wr_targets, 'Targeted WR route'),
        _layer('wr_receptions', wr_receptions, 'Confirmed completed reception'),
    ])
    mo.vstack([mo.md("**WR dataset layers** — `wr_plays` and below are the development sample"),
               mo.ui.table(_layers, pagination=False)])
    return dev_draft_years, standard_wr_alignments, wr_all, wr_plays, wr_receptions, wr_routes, wr_targets


@app.cell
def _(alt, mo, pd, play_keys, wr_all, wr_routes):
    # Each stage is a cumulative filter on wr_all; stage 4 is where the 2025 class is set aside.
    _stages = {
        'Participation': pd.Series(True, index=wr_all.index),
        'Regular season': wr_all.season_type.eq('REG'),
        'Non-nullified': wr_all.play_nullified_by_penalty.eq('N'),
        'Development sample': wr_all.sample_split.eq('development'),
        'Recorded route': wr_all.route_ran.notna(),
        'Targeted': wr_all.is_target,
        'Reception': wr_all.is_reception,
    }
    _order = list(_stages)
    _cumulative = pd.Series(True, index=wr_all.index)
    _frames = []
    for _i, (_stage, _mask) in enumerate(_stages.items(), 1):
        _cumulative = _cumulative & _mask
        _rows = wr_all.loc[_cumulative]
        _by_year = pd.concat([_rows.assign(draft_year=_rows.draft_year.astype(str)),
                              _rows.assign(draft_year='all')])
        for _year, _g in _by_year.groupby('draft_year', sort=False):
            _frames.append({
                'stage_order': _i, 'stage': _stage, 'draft_year': _year, 'rows': len(_g),
                'unique_wrs': _g.nfl_id.nunique(),
                'unique_plays': _g.groupby(play_keys).ngroups,
                'unique_games': _g.game_id.nunique(),
                'first_down_receptions': int(_g.is_first_down.sum()),
                'touchdown_receptions': int(_g.is_touchdown.sum()),
                'screens': int(_g.is_screen.sum()),
                'nonstandard_alignments': int((~_g.is_standard_alignment).sum()),
                'separation_available': (round(float(_g.separation_at_pass_forward.notna().mean()), 3)
                                         if len(_g) else None),
                'receptions_missing_expected_yac': int((_g.is_reception & _g.expected_yards_after_catch.isna()).sum()),
            })
    wr_cohort_summary = pd.DataFrame(_frames)
    _base = wr_cohort_summary.loc[wr_cohort_summary.stage_order.eq(1)].set_index('draft_year')['rows']
    wr_cohort_summary['share_of_participation'] = wr_cohort_summary['rows'] / wr_cohort_summary.draft_year.map(_base)

    # Opportunity is uneven: regular-season routes per development WR.
    _routes_per_wr = wr_routes.groupby(['nfl_id', 'draft_year']).size().rename('routes').reset_index()

    def _top_quarter_share(s):
        _s = s.sort_values(ascending=False)
        return _s.iloc[: max(1, round(len(_s) * 0.25))].sum() / _s.sum()

    _opportunity = (_routes_per_wr.groupby('draft_year')['routes']
                    .agg(wrs='size', median='median', p25=lambda s: s.quantile(.25),
                         p75=lambda s: s.quantile(.75), max_routes='max', top_quarter_share=_top_quarter_share)
                    .reset_index())
    _cohort_chart = (alt.Chart(wr_cohort_summary.loc[wr_cohort_summary.draft_year.ne('all')])
                     .mark_bar().encode(
                         x=alt.X('stage:N', sort=_order, axis=alt.Axis(labelAngle=-25, title=None)),
                         y=alt.Y('rows:Q', title='Rows'),
                         xOffset='draft_year:N',
                         color=alt.Color('draft_year:N', title='Draft class'),
                         tooltip=['stage', 'draft_year', 'rows', 'unique_wrs', 'unique_plays',
                                  alt.Tooltip('share_of_participation:Q', format='.1%')],
                     ).properties(width='container', height=260))
    _opportunity_chart = alt.Chart(_routes_per_wr).mark_bar().encode(
        x=alt.X('routes:Q', bin=alt.Bin(maxbins=24), title='Regular-season routes per WR (2023–2025 seasons)'),
        y=alt.Y('count():Q', title='WRs'),
        color=alt.Color('draft_year:N', title='Draft class'),
        tooltip=['draft_year:N', 'count():Q'],
    ).properties(width='container', height=150)

    _t = wr_cohort_summary.loc[wr_cohort_summary.draft_year.eq('all')].set_index('stage')
    _set_aside = _t.loc['Non-nullified', 'rows'] - _t.loc['Development sample', 'rows']
    mo.vstack([
        mo.ui.table(wr_cohort_summary, pagination=False,
                    label='One row per funnel stage and draft class ("all" = every class)'),
        _cohort_chart,
        mo.md(f"""
        **Reading the funnel.** {_t.loc['Participation', 'rows']:,} WR player-play rows become
        {_t.loc['Regular season', 'rows']:,} regular-season rows and {_t.loc['Non-nullified', 'rows']:,}
        non-nullified rows. {_set_aside:,} rows from the 2025 draft class are set aside as final
        evaluation data, leaving {_t.loc['Development sample', 'rows']:,} development rows
        (`wr_plays`). Every one of them has a recorded route, so `wr_routes` has
        {_t.loc['Recorded route', 'rows']:,} rows; {_t.loc['Targeted', 'rows']:,} were targeted and
        {_t.loc['Reception', 'rows']:,} were caught, by {_t.loc['Reception', 'unique_wrs']:,} of the
        {_t.loc['Recorded route', 'unique_wrs']:,} development WRs who ran a route.

        First-down receptions ({_t.loc['Reception', 'first_down_receptions']:,}) and touchdown
        receptions ({_t.loc['Reception', 'touchdown_receptions']:,}) are **overlapping** outcomes
        within receptions — every touchdown is also a first down — so they are shown as counts and
        never added together. {_t.loc['Recorded route', 'screens']:,} development routes are screens
        and {_t.loc['Recorded route', 'nonstandard_alignments']:,} carry a non-standard alignment
        label; both stay in every denominator. Separation at pass forward is populated on
        {_t.loc['Recorded route', 'separation_available']:.1%} of development routes, and
        {_t.loc['Reception', 'receptions_missing_expected_yac']:,} receptions lack expected YAC.
        """),
        mo.md(f"""
        **Uneven opportunity.** Routes per WR are right-skewed: the busiest quarter of development
        WRs ran {_top_quarter_share(_routes_per_wr['routes']):.0%} of all routes, so per-WR rates in
        Phase 3 will need minimum-sample rules and opportunity-sensitivity checks.
        """),
        _opportunity_chart,
        mo.ui.table(_opportunity, pagination=False, label='Regular-season routes per development WR'),
    ])
    return wr_cohort_summary


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## 8. Football metrics primer

    Each metric answers a different question about the same play. The running example is a
    **5-yard catch on 3rd-and-4** versus a **5-yard catch on 3rd-and-10** from the same spot —
    identical production, different consequences.

    | Metric | Question | How it is measured here | 5 yd on 3rd-and-4 | 5 yd on 3rd-and-10 |
    |---|---|---|---|---|
    | Receiving yards | How much yardage did the reception gain? | `rec_yards` on the receiver's row (air yards + yards after catch) | 5 | 5 |
    | First down | Did the reception sustain the drive? | `is_first_down`: reception with `rec_yards >= yards_to_go`, or a touchdown (inclusive) | Yes — new set of downs | No — now 4th-and-5 |
    | Touchdown | Did the receiver score? | `is_touchdown`: play description announces a TOUCHDOWN for this receiver (§4 proxy) | — | — |
    | Expected points added (EPA) | How much did the play change expected scoring value? | `expected_points_added`, play-level, identical on every player's row | Positive: 1st-and-10 is worth more than 3rd-and-4 | Negative: 4th-and-5 usually ends the drive |
    | Success rate | How often was EPA positive? | `positive_epa` per route or per target | Positive | Negative |
    | Win probability added (WPA) | How much did the play change the chance of winning? | `home_team_win_probability_added` or `visitor_team_win_probility_added` for the receiver's team; depends on score and clock | — | — |
    | Yards after catch (YAC) | How much yardage followed the catch? | `yards_after_catch` | — | — |
    | YAC over expected | How much more or less yardage followed the catch than expected? | `yards_after_catch - expected_yards_after_catch` | — | — |

    **Why five yards is not always worth five yards.** Expected points is the average number of
    points teams score from a given situation — down, distance and spot on the field. Before the
    snap, 3rd-and-4 is worth a little more than 3rd-and-10 because it is easier to convert. After
    a 5-yard catch, 3rd-and-4 becomes 1st-and-10 (keep driving) while 3rd-and-10 becomes 4th-and-5
    (the drive is probably over). EPA is the *change* in that value, so the same yardage can be
    positive in one case and negative in the other. §11 measures both on real plays.

    **Three different "scoring" quantities.** *Expected points* is an average — it can be
    fractional and is not a probability. *Receiving touchdown probability* is the chance that this
    receiver scores on a given route or target — a per-play rate we can estimate as touchdowns per
    target. *Probability of scoring on the drive* needs a drive identifier to group plays into
    possessions; **no drive identifier exists in `player_play.csv`**, so drive-level estimates are
    not attempted here.
    """)


@app.cell
def _(mo, pd, wr_routes):
    # is_target, is_reception, is_first_down and is_touchdown are direct labels or validated
    # proxies defined with the WR dataset in §6; the remaining fields are engineered here.
    wr_route_outcomes = wr_routes.assign(
        is_explosive=lambda d: d.is_reception & d.rec_yards.ge(20),
        positive_epa=lambda d: d.expected_points_added.gt(0),
        target_epa=lambda d: d.expected_points_added.where(d.is_target, 0.0)
                              .where(d.target.notna() & d.expected_points_added.notna()),
        yac_over_expected=lambda d: (d.yards_after_catch - d.expected_yards_after_catch).where(d.is_reception),
    )
    _definitions = {
        'is_target': 'Pass directed to this WR (`target == True`)',
        'is_reception': 'Confirmed catch (`target` and `rec_yards` populated)',
        'is_first_down': 'Reception with `rec_yards >= yards_to_go`, or a touchdown (inclusive)',
        'is_explosive': 'Reception gaining at least 20 yards',
        'is_touchdown': 'Reception on a play announced as TOUCHDOWN that names the receiver, with no fumble or lateral',
        'positive_epa': 'Play EPA above zero — shared by every player on the play',
        'target_epa': 'Play EPA on a confirmed target, 0 on a confirmed non-target, missing when either is unknown',
        'yac_over_expected': '`yards_after_catch - expected_yards_after_catch` on receptions, missing elsewhere',
    }
    outcome_availability = pd.DataFrame([{
        'field': _f, 'definition': _def, 'rows': len(wr_route_outcomes),
        'populated': int(wr_route_outcomes[_f].notna().sum()),
        'true_or_positive': int(wr_route_outcomes[_f].gt(0).sum()),
        'missing': int(wr_route_outcomes[_f].isna().sum()),
    } for _f, _def in _definitions.items()])
    mo.ui.table(outcome_availability, pagination=False,
                label='One row per outcome field (denominator: development regular-season routes)')
    return outcome_availability, wr_route_outcomes


@app.cell
def _(alt, mo, pd, play_keys, wr_plays, wr_route_outcomes):
    _epa = 'expected_points_added'
    _o = wr_route_outcomes
    _groups = {
        'All observed pass plays (one row per play)': wr_plays.drop_duplicates(play_keys),
        'WR routes, not targeted': _o.loc[~_o.is_target],
        'WR targets': _o.loc[_o.is_target],
        'Completions': _o.loc[_o.is_reception],
        'Incompletions': _o.loc[_o.is_target & ~_o.is_reception],
        'First-down receptions': _o.loc[_o.is_first_down],
        'Explosive receptions (20+ yd)': _o.loc[_o.is_explosive],
        'Touchdown receptions': _o.loc[_o.is_touchdown],
    }
    _subsets = {'Completions': 'subset of targets', 'Incompletions': 'subset of targets',
                'First-down receptions': 'subset of completions',
                'Explosive receptions (20+ yd)': 'subset of completions',
                'Touchdown receptions': 'subset of completions'}
    _order = list(_groups)

    def _box_stats(s):
        # Tukey whiskers: the most extreme values within 1.5 × IQR of the box (outlier points are not drawn).
        _q1, _q3 = s.quantile(.25), s.quantile(.75)
        _iqr = 1.5 * (_q3 - _q1)
        return {'p25': _q1, 'p75': _q3, 'whisker_low': s[s.ge(_q1 - _iqr)].min(),
                'whisker_high': s[s.le(_q3 + _iqr)].max()}

    epa_distribution_summary = pd.DataFrame([{
        'group': _g, 'overlap': _subsets.get(_g, 'disjoint from the other groups'), 'rows': len(_d),
        'unique_plays': _d.groupby(play_keys).ngroups, 'unique_wrs': _d.nfl_id.nunique(),
        'mean_epa': _d[_epa].mean(), 'median_epa': _d[_epa].median(), 'sd_epa': _d[_epa].std(),
        'p10': _d[_epa].quantile(.1), 'p90': _d[_epa].quantile(.9),
        'share_positive_epa': _d[_epa].gt(0).mean(), **_box_stats(_d[_epa]),
    } for _g, _d in _groups.items()])

    # Pre-aggregated box plot drawn from the summary table: the full long table (~36k rows) exceeds
    # altair's row limit for charts, so box, whiskers, median and mean are computed in pandas.
    _y = alt.Y('group:N', sort=_order, title=None)
    _boxes = alt.Chart(epa_distribution_summary).encode(y=_y)
    _tips = ['group', 'rows', alt.Tooltip('mean_epa:Q', format='.2f'),
             alt.Tooltip('median_epa:Q', format='.2f'), alt.Tooltip('share_positive_epa:Q', format='.1%')]
    _chart = (alt.Chart(pd.DataFrame({'x': [0]})).mark_rule(strokeDash=[4, 4], color='grey').encode(x='x:Q')
              + _boxes.mark_rule(color='grey').encode(x='whisker_low:Q', x2='whisker_high:Q')
              + _boxes.mark_bar(size=20, opacity=0.8, stroke='black', fill='#4c78a8').encode(x='p25:Q', x2='p75:Q', tooltip=_tips)
              + _boxes.mark_tick(color='black', size=20, thickness=3).encode(x='median_epa:Q')
              + _boxes.mark_point(shape='diamond', color='firebrick', size=70).encode(x='mean_epa:Q')
              ).properties(width='container', height=280)

    _s = epa_distribution_summary.set_index('group')
    mo.vstack([
        mo.ui.table(epa_distribution_summary, pagination=False,
                    label='One row per outcome group (EPA is play-level)'),
        _chart,
        mo.md(f"""
        **Reading the distributions.** Boxes span the 25th to 75th percentile with a black median
        tick; whiskers reach 1.5 × IQR (outlier points are omitted); red diamonds are means; the
        dashed line is zero EPA. Every group's EPA is the *play's* EPA — the same number sits on
        every player row of that play — so the groups differ only by which routes are selected.

        The average observed pass play is worth {_s.loc['All observed pass plays (one row per play)', 'mean_epa']:+.2f} EPA,
        while plays directed at a development WR average {_s.loc['WR targets', 'mean_epa']:+.2f} and
        routes that were not targeted sit at {_s.loc['WR routes, not targeted', 'mean_epa']:+.2f}.
        Quarterbacks choose where to throw, so targeted routes are not a random sample of routes.
        Completions average {_s.loc['Completions', 'mean_epa']:+.2f} and incompletions
        {_s.loc['Incompletions', 'mean_epa']:+.2f}. The first-down, explosive and touchdown groups
        are **subsets of completions** and overlap each other — a 25-yard touchdown is in all three —
        which is why their means rise in order: {_s.loc['First-down receptions', 'mean_epa']:+.2f},
        {_s.loc['Explosive receptions (20+ yd)', 'mean_epa']:+.2f},
        {_s.loc['Touchdown receptions', 'mean_epa']:+.2f}.

        **Caveats.** The observed population contains only plays that actually happened: a route's
        EPA is conditional on the quarterback's decision to throw (or not) and on the play's down,
        distance and field position. Play-level EPA cannot separate the receiver's catch from the
        throw, the pass protection or a defensive penalty. It measures the value of plays directed
        to the receiver, not individual credit.
        """),
    ])
    return epa_distribution_summary


@app.cell
def _(alt, mo, pd, wr_receptions):
    _epa = 'expected_points_added'
    _bins = [-100, -0.5, 4.5, 9.5, 19.5, 29.5, 49.5, 200]
    _labels = ['< 0', '0–4', '5–9', '10–19', '20–29', '30–49', '50+']
    _downs = {1: '1st', 2: '2nd', 3: '3rd', 4: '4th'}
    _down_order = list(_downs.values())
    _rec = wr_receptions.assign(
        yard_bucket=lambda d: pd.cut(d.rec_yards, bins=_bins, labels=_labels),
        down_label=lambda d: d.down.astype(int).map(_downs))

    # One row per receiving-yardage bucket and down.
    yards_epa_summary = (_rec.groupby(['yard_bucket', 'down'], observed=True)
                         .agg(receptions=('rec_yards', 'size'), mean_yards_to_go=('yards_to_go', 'mean'),
                              mean_epa=(_epa, 'mean'), median_epa=(_epa, 'median'),
                              share_positive_epa=(_epa, lambda s: s.gt(0).mean()),
                              share_first_down=('is_first_down', 'mean'))
                         .reset_index()
                         .assign(down_label=lambda d: d.down.astype(int).map(_downs)))
    _color = alt.Color('down_label:O', sort=_down_order, title='Down')
    _scatter = alt.Chart(_rec).mark_circle(size=12, opacity=0.45).encode(
        x=alt.X('rec_yards:Q', title='Receiving yards'),
        y=alt.Y(f'{_epa}:Q', title='Expected points added'),
        color=_color,
        tooltip=['display_name', 'down_label', 'yards_to_go', 'rec_yards', 'yards_after_catch',
                 alt.Tooltip(f'{_epa}:Q', format='.2f'), 'play_description'],
    ).properties(width='container', height=300).interactive()
    _lines = alt.Chart(yards_epa_summary).mark_line(point=True).encode(
        x=alt.X('yard_bucket:O', sort=_labels, title='Receiving yards'),
        y=alt.Y('mean_epa:Q', title='Mean EPA'),
        color=_color,
        tooltip=['yard_bucket', 'down_label', 'receptions', alt.Tooltip('mean_epa:Q', format='.2f'),
                 alt.Tooltip('median_epa:Q', format='.2f'), alt.Tooltip('share_positive_epa:Q', format='.1%')],
    ).properties(width='container', height=220)
    _boxes = alt.Chart(_rec).mark_boxplot(extent=1.5).encode(
        x=alt.X('yard_bucket:O', sort=_labels, title='Receiving yards'),
        y=alt.Y(f'{_epa}:Q', title='EPA'),
    ).facet(column=alt.Column('down_label:O', title='Down', sort=_down_order,
                              header=alt.Header(titleOrient='bottom'))
            ).properties(width=170, height=220)

    # Same gain, different situation: 3rd-down receptions of 4–6 yards split by yards to go.
    _similar = _rec.loc[_rec.rec_yards.between(4, 6) & _rec.down.eq(3)].copy()
    _similar['situation'] = pd.cut(
        _similar.yards_to_go, [0, 4, 6, 100],
        labels=['3rd and ≤4: the catch converts', '3rd and 5–6: borderline', '3rd and ≥7: the catch falls short'])
    similar_gain_summary = (_similar.groupby('situation', observed=False)
                            .agg(receptions=('rec_yards', 'size'), mean_yards_to_go=('yards_to_go', 'mean'),
                                 mean_epa=(_epa, 'mean'), share_first_down=('is_first_down', 'mean'))
                            .reset_index())
    def _spread(g):
        # lowest, median and highest EPA in the group; skips empty groups
        _g = g.sort_values(_epa)
        return _g.iloc[sorted({0, len(_g) // 2, len(_g) - 1})] if len(_g) else _g

    _examples = _similar.groupby('situation', observed=False, group_keys=False).apply(_spread, include_groups=False)
    _example_cols = ['display_name', 'yards_to_go', 'rec_yards', 'yards_after_catch', _epa, 'play_description']

    _b = yards_epa_summary.loc[yards_epa_summary.yard_bucket.eq(_labels[2])].set_index('down_label')
    _a = similar_gain_summary.set_index('situation')
    mo.vstack([
        mo.ui.table(yards_epa_summary, pagination=False,
                    label='One row per receiving-yardage bucket and down (development receptions)'),
        _scatter,
        mo.md(f"""
        **Yards and EPA agree on direction, not on magnitude.** Every additional yard is worth more
        EPA, but the lines separate by down: in the {_labels[2]}-yard bucket, a reception averages
        {_b.loc['1st', 'mean_epa']:+.2f} EPA on 1st down and {_b.loc['3rd', 'mean_epa']:+.2f} on 3rd
        down. Within a bucket the distributions overlap heavily — the box plots show that the same
        yardage can be a positive or a negative play — because down, distance and field position
        move the baseline.
        """),
        _lines,
        _boxes,
        mo.ui.table(similar_gain_summary, pagination=False,
                    label='Comparable gains, different situations: 3rd-down receptions of 4–6 yards'),
        mo.ui.table(_examples[_example_cols].rename(columns={_epa: 'epa'}),
                    label='Lowest, median and highest EPA in each situation'),
        mo.md(f"""
        **Same gain, different value.** Among 3rd-down receptions of 4–6 yards, a catch on
        3rd-and-4-or-fewer averages {_a.iloc[0]['mean_epa']:+.2f} EPA and converts
        {_a.iloc[0]['share_first_down']:.0%} of the time; on 3rd-and-7-or-more the identical yardage
        averages {_a.iloc[2]['mean_epa']:+.2f} EPA and converts {_a.iloc[2]['share_first_down']:.0%}.
        Yards measure production; EPA measures production *in context*. A receiver metric built on
        yards rewards both catches equally; one built on EPA rewards the conversion.

        **Caveats.** EPA on a reception also reflects field position, score and the throw itself.
        Buckets on 4th down are thin — check `receptions` before comparing. Laterals and penalty
        yards can make `rec_yards` differ from play yards (§4).
        """),
    ])
    return similar_gain_summary, yards_epa_summary


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## 12. Opportunity and efficiency

    Total yardage mixes volume with quality. Split yards per route run into three rates, each on a
    **consistent population** so that every denominator is non-zero:

    ```text
    Yards per route run (YPRR) = targets per route × receptions per target × yards per reception
                               = (targets / routes)   × (receptions / targets) × (yards / receptions)
                               = yards / routes
    ```

    - **Targets per route** (opportunity) — how often the quarterback throws to this receiver when
      they run a route. Depends on role, scheme, trust and how often the receiver is on the field
      in passing situations.
    - **Receptions per target** (conversion, or catch rate) — how often a throw their way is
      completed. Depends on hands, throw accuracy and difficulty, and the defender.
    - **Yards per reception** (gain) — how big the catches are. Deep targets produce fewer catches
      but more yards per catch.

    Two receivers can reach the same yardage by different roads. Over 400 routes each:

    | | Routes | Targets / route | Receptions / target | Yards / reception | Yards | YPRR |
    |---|---|---|---|---|---|---|
    | Deep threat | 400 | 0.14 | 0.50 | 20 | 560 | 1.40 |
    | Possession target | 400 | 0.20 | 0.70 | 10 | 560 | 1.40 |

    Same yards and the same YPRR — but the deep threat scores more per catch and the possession
    target keeps the chains moving with twice as many catches. A metric that reports only one of
    the three rates would call these receivers opposites; the decomposition shows they are
    different, not better or worse.

    **Division rule.** Every rate is count ÷ count on the *same* filtered population: routes for
    targets per route, targets for receptions per target, receptions for yards per reception.
    Mixing populations (yards from all receptions divided by only targeted routes, say) breaks
    the identity and penalises players with low target rates.

    The identity is checked on the development sample below, followed by the Phase 1 checkpoint.
    """)


@app.cell
def _(mo, pd, wr_cohort_summary, wr_receptions, wr_routes, wr_targets):
    _yards = wr_receptions.rec_yards.sum()
    _tpr = len(wr_targets) / len(wr_routes)
    _rpt = len(wr_receptions) / len(wr_targets)
    _ypr = _yards / len(wr_receptions)
    decomposition_check = pd.DataFrame([{
        'population': 'Development WR routes, regular season',
        'routes': len(wr_routes), 'targets': len(wr_targets), 'receptions': len(wr_receptions),
        'receiving_yards': _yards,
        'targets_per_route': _tpr, 'receptions_per_target': _rpt, 'yards_per_reception': _ypr,
        'yprr_direct': _yards / len(wr_routes), 'yprr_product': _tpr * _rpt * _ypr,
    }])
    _t = wr_cohort_summary.loc[wr_cohort_summary.draft_year.eq('all')].set_index('stage')
    mo.vstack([
        mo.ui.table(decomposition_check, pagination=False,
                    label='Identity check: YPRR = targets/route × receptions/target × yards/reception'),
        mo.md(f"""
        ### Phase 1 checkpoint — review before Phase 2

        **What the data support.** {_t.loc['Development sample', 'rows']:,} development routes from
        {_t.loc['Development sample', 'unique_wrs']:,} WRs, {_t.loc['Targeted', 'rows']:,} targets and
        {_t.loc['Reception', 'rows']:,} receptions. Receiving yards, first downs, touchdowns, EPA and
        YAC over expected are all available on these rows; first downs and touchdowns are validated
        proxies, not source labels (§4).

        **Decisions to confirm:**

        1. **Cohort** — all roster WRs, regular season, development = 2023–2024 draft classes,
           2025 class held out. Screens and non-standard alignments are kept and flagged.
        2. **Denominators** — routes (all labelled), targets (at most one per play), receptions.
           Play-level EPA is attached to the targeted route or de-duplicated per play.
        3. **Available outcomes** — `is_target`, `is_reception`, `is_first_down`, `is_explosive`,
           `is_touchdown`, `positive_epa`, `target_epa`, `yac_over_expected` (the last is missing on
           {_t.loc['Reception', 'receptions_missing_expected_yac']:,} receptions).
        4. **EPA interpretation** — the value of plays directed to the receiver, in context; not
           individual credit, and conditional on the quarterback's choice to throw.

        The §4 audit facts are recorded in `FINDINGS.md` (F9 onward). Phase 2 starts with
        route-level frequency and productivity on the same `wr_route_outcomes` rows.
        """),
    ])
    return decomposition_check


if __name__ == "__main__":
    app.run()
