import marimo

__generated_with = "0.26.1"
app = marimo.App(width="medium")


@app.cell
def _():
    import marimo as mo
    from pathlib import Path

    return Path, mo


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    # NFL Big Data Bowl 2027

    Start here for exploratory analysis. See `docs/challenge.md` for the challenge,
    `docs/data_definition.md` for the data dictionary, and `plan.md` for research direction.

    **Research log**

    - **Question / hypothesis:** To be defined.
    - **Cohort and exclusions:** To be defined before analysis.
    - **Features and target:** To be defined.
    - **Validation:** Keep players separated across splits; assess draft-class generalization.
    - **Results, limitations, and next decision:** Record after each experiment.

    Keep raw data unchanged. Start with an interpretable baseline.
    """)


@app.cell
def _(Path):
    project_root = Path(__file__).resolve().parents[1]
    data_dir = project_root / "data"
    return (data_dir,)


@app.cell
def _():
    import pandas as pd

    return (pd,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Q1 — What has happened by the throw?

    The dictionary describes `separation_at_pass_forward` as yards to the nearest defender at release. A quarterback can anticipate the cut or wait until a defender has recovered. How often could the snapshot reflect a full braking and reacceleration sequence?

    **Development sample:** 2023 draft WRs with WR drills and 2023 tracking. Q1 §2 filters, targets and non-targets. Require unique snap and throw events and continuous 0.1 s frames between them. No later frames.
    """)


@app.cell
def _(data_dir, pd):
    q1_keys = ['game_id', 'play_id', 'nfl_id']  # F7
    _players = pd.read_csv(data_dir / 'players.csv', usecols=['nfl_id','draft_year','nfl_position'])
    _drills = pd.read_csv(data_dir / 'combine_tracking.csv', usecols=['nfl_id','entity_type','drill_type'])
    _wr = _players.query("draft_year == 2023 and nfl_position == 'WR'")
    _tested = _drills.query("entity_type == 'PLAYER' and drill_type == 'SKILL_DRILLS_WR'")
    q1_wr = _wr.loc[_wr.nfl_id.isin(_tested.nfl_id), 'nfl_id']

    _games = pd.read_csv(data_dir / 'games.csv', usecols=['game_id','season','season_type'])
    _plays = pd.read_csv(data_dir / 'player_play.csv', usecols=q1_keys + [
        'lined_up_position','route_ran','play_nullified_by_penalty','team_coverage_man_zone',
        'separation_at_pass_forward','target','cushion'])
    q1_plays = _plays.loc[
        _plays.nfl_id.isin(q1_wr)
        & _plays.lined_up_position.isin(['WR','SLOT_WR'])
        & _plays.route_ran.fillna('NA').ne('SCREEN')
        & _plays.play_nullified_by_penalty.eq('N')
        & _plays.separation_at_pass_forward.notna()
    ].merge(_games.query('season == 2023'), on='game_id', validate='many_to_one')
    q1_plays.head()

    return q1_keys, q1_plays


@app.cell
def _(data_dir, pd, q1_keys, q1_plays):
    _tracking = pd.read_csv(data_dir / 'game_tracking_2023.csv',
                            usecols=q1_keys + ['time','event','s','dir'])
    _matched = _tracking.merge(q1_plays[q1_keys], on=q1_keys, validate='many_to_one')
    _matched['time'] = pd.to_datetime(_matched.time)
    _events = _matched.loc[_matched.event.isin(['ball_snap','pass_forward'])]
    _unique = _events.loc[~_events.duplicated(q1_keys + ['event'], keep=False)]
    _bounds = _unique.pivot(index=q1_keys, columns='event', values='time').dropna()
    _window = _matched.join(_bounds, on=q1_keys)
    _window = _window.loc[_window.time.between(_window.ball_snap, _window.pass_forward)]
    _window = _window.sort_values(q1_keys + ['time']).reset_index(drop=True)
    _dt = _window.groupby(q1_keys).time.diff()
    _window['bad_step'] = _dt.notna() & _dt.ne(pd.Timedelta(milliseconds=100))
    q1_frames = _window.loc[~_window.groupby(q1_keys).bad_step.transform('any'),
                            q1_keys + ['time','event','s','dir']].copy()
    print(len(q1_plays), 'eligible;', _matched.groupby(q1_keys).ngroups, 'matched;',
          q1_frames.groupby(q1_keys).ngroups, 'usable routes')
    q1_frames.head()
    return (q1_frames,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Timing screen
    All percentages use the full row denominator. From ≥4 yd/s, require a loss of ≥0.75 yd/s in 0.5 s, then also a net turn >45° from the start by 1 s, then also a gain ≥0.75 yd/s from the slowed speed to the 1 s mark. The looser screen uses 0.5 yd/s and 30°. Groups overlap across route, season type and coverage (`NA` = missing coverage).
    """)


@app.cell
def _(pd, q1_frames, q1_keys, q1_plays):
    # F1, F5: speed change and wrapped heading difference, exploratory thresholds.
    _by_route = q1_frames.groupby(q1_keys, sort=False)
    _speed = _by_route.s.rolling(3, center=True).median().droplevel(q1_keys)
    _trace = q1_frames.assign(speed=_speed, heading=q1_frames.dir.where(_speed.notna()))
    _g = _trace.groupby(q1_keys, sort=False)
    _entry = _g.speed.shift(5)
    _loss = _entry - _trace.speed
    _gain = _g.speed.shift(-5) - _trace.speed
    _start = _g.heading.shift(5)
    # Largest net turn from entry to any frame 0.5–1.0 s after entry.
    _angle = pd.concat([((_g.heading.shift(-i) - _start + 180) % 360 - 180).abs()
                        for i in range(6)], axis=1).max(axis=1)
    _brake = _entry.ge(4) & _loss.ge(.75)
    _turn = _brake & _angle.gt(45)
    _flags = _trace[q1_keys].assign(
        brake=_brake, turn=_turn, gain=_turn & _gain.ge(.75),
        loose=_entry.ge(4) & _loss.ge(.5) & _angle.gt(30) & _gain.ge(.5))
    q1_sample = q1_plays.merge(_flags.groupby(q1_keys).any(), on=q1_keys, validate='one_to_one')
    q1_sample.head()
    return (q1_sample,)


@app.cell
def _(mo, pd, q1_sample):
    _labels = pd.DataFrame({
        'overall': 'all', 'season': 'Season: ' + q1_sample.season_type,
        'route': 'Route: ' + q1_sample.route_ran.fillna('NA'),
        'coverage': 'Coverage: ' + q1_sample.team_coverage_man_zone.fillna('NA')})
    _long = _labels.melt(value_name='Group', ignore_index=False).join(q1_sample)
    q1_results = _long.groupby('Group').agg(**{
        'Routes': ('nfl_id','size'), 'WRs': ('nfl_id','nunique'),
        'Median gap (yd)': ('separation_at_pass_forward','median'),
        'Brake %': ('brake','mean'), '+ turn %': ('turn','mean'), '+ gain %': ('gain','mean'),
        'All three (n)': ('gain','sum'), 'Looser all three %': ('loose','mean')
    }).sort_values('Routes', ascending=False).reset_index()
    _rates = q1_results.filter(regex='%$').columns
    q1_results[_rates] = (100 * q1_results[_rates]).round(1)
    q1_results['Median gap (yd)'] = q1_results['Median gap (yd)'].map(lambda x: round(x, 2))
    mo.ui.table(q1_results, pagination=False)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ### Interpretation — space at release versus space created

    **198 of 6,069 regular-season routes (3.3%)** pass all three checks, rising to **5.0%** with looser thresholds. These are screen hits, not the true frequency of cuts. The screen can miss slower exits, early throws and gradual turns, and it cannot identify a plant with certainty.

    - **Braking:** a hitch asks the WR to stop and face the quarterback. Slowing can be the whole job. Compare braking from CURL and COMEBACK reps (F5) to in-game slowing at similar entry speeds.
    - **Reacceleration:** look for comparable turns on IN and OUT routes and compare exit speed at a fixed time after the plant. Require that window to finish before release for same-play separation analysis. GO is a useful contrast.
    - **Separation:** keep the locked all-route model as a broad prediction test. Check man coverage separately. In zone, defenders protect space, so scheme can leave a receiver open. Even in man, the nearest defender may change. Subtracting pre-snap cushion cannot isolate yards created by a cut (F3).

    Validate the movement screen against individual traces before using it for selection. Selecting only successful speed gains would exclude slow exits by design. Time after release can inform movement validation separately.
    """)


if __name__ == "__main__":
    app.run()
