import marimo

__generated_with = "0.26.1"
app = marimo.App()


@app.cell
def _():
    return


@app.cell
def _():
    import marimo as mo

    return (mo,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    """)


@app.cell
def load_combine_tracking(mo):
    from pathlib import Path
    import pandas as pd

    project_root = Path(__file__).resolve().parents[1]
    combine_tracking_path = project_root / "data" / "combine_tracking.csv"

    combine_tracking = pd.read_csv(combine_tracking_path, parse_dates=["time"])

    mo.vstack([
        mo.md(f"**Shape:** {combine_tracking.shape[0]:,} rows × {combine_tracking.shape[1]} columns"),
        mo.ui.table(combine_tracking.head(20)),
    ])

    return combine_tracking, pd, project_root


@app.cell
def merge_players_tracking(combine_tracking, mo, pd, project_root):
    players = pd.read_csv(project_root / "data" / "players.csv")

    # draft_year exists in both tables (verified 100% match); keep tracking's to avoid _x/_y suffixes.
    tracking_with_players = combine_tracking.merge(
        players.drop(columns="draft_year"),
        on="nfl_id",
        how="left",
        validate="many_to_one",
    )

    mo.vstack([
        mo.md(f"**Shape:** {tracking_with_players.shape[0]:,} rows × {tracking_with_players.shape[1]} columns"),
        mo.ui.table(tracking_with_players.head(20)),
    ])

    return players, tracking_with_players


@app.cell
def summarize_attempts(mo, tracking_with_players):
    _player_rows = tracking_with_players.loc[tracking_with_players["entity_type"] == "PLAYER"]

    attempt_summary = (
        _player_rows.groupby(["nfl_id", "drill_name", "attempt"], sort=False)
        .agg(
            event_count=("event_id", "nunique"),
            drill_type=("drill_type", "first"),
            display_name=("display_name", "first"),
            nfl_position=("nfl_position", "first"),
            n_frames=("time", "size"),
            duration_s=("time", lambda s: (s.max() - s.min()).total_seconds()),
            peak_speed_yds=("s", "max"),
            mean_speed_yds=("s", "mean"),
            peak_accel_yds2=("a", "max"),
            total_distance_yds=("dis", "sum"),
        )
        .reset_index()
    )

    mo.vstack([
        mo.md(
            f"**Groups:** {len(attempt_summary):,}  |  "
            f"**Groups spanning >1 event_id:** {(attempt_summary['event_count'] > 1).sum()}"
        ),
        mo.ui.table(attempt_summary.head(20)),
    ])

    return (attempt_summary,)


@app.cell
def _(alt, attempt_summary):
    # replace _df with your data source
    _chart = (
        alt.Chart(attempt_summary)
        .mark_point()
        .encode(
            x=alt.X(field='display_name', type='nominal'),
            y=alt.Y(field='peak_accel_yds2', type='quantitative', aggregate='mean'),
            tooltip=[
                alt.Tooltip(field='display_name'),
                alt.Tooltip(field='peak_accel_yds2', aggregate='mean', format=',.2f')
            ]
        )
        .properties(
            height=290,
            width='container',
            config={
                'axis': {
                    'grid': True
                }
            }
        )
    )
    _chart


@app.cell
def _():
    import altair as alt

    return (alt,)


@app.cell
def split_by_drill_name(attempt_summary, mo, pd):
    drill_dfs = {
        drill_name: group.reset_index(drop=True)
        for drill_name, group in attempt_summary.groupby("drill_name", sort=True)
    }

    _drill_overview = pd.DataFrame({
        "drill_name": list(drill_dfs.keys()),
        "n_rows": [len(d) for d in drill_dfs.values()],
    }).sort_values("n_rows", ascending=False)

    mo.vstack([
        mo.md(f"**Created {len(drill_dfs)} DataFrames** in `drill_dfs`"),
        mo.ui.table(_drill_overview),
    ])

    return (drill_dfs,)


@app.cell
def prepare_forty_data(combine_tracking, drill_dfs, mo, pd, project_root):
    combine_results = pd.read_csv(
        project_root / "data" / "combine_results.csv",
        usecols=["nfl_id", "combine_position", "forty", "ten_yd_split", "combine_weight", "ngs_athleticism_score"],
    )

    forty_attempts = drill_dfs["FORTY_YARD_DASH"].merge(
        combine_results,
        on="nfl_id",
        how="left",
        validate="many_to_one",
    )
    forty_attempts["peak_speed_mph"] = forty_attempts["peak_speed_yds"] * (3600 / 1760)

    forty_frames = combine_tracking.loc[
        (combine_tracking["drill_name"] == "FORTY_YARD_DASH")
        & (combine_tracking["entity_type"] == "PLAYER")
    ].merge(
        combine_results[["nfl_id", "combine_position", "forty"]],
        on="nfl_id",
        how="left",
        validate="many_to_one",
    )

    forty_frames = forty_frames.sort_values(["event_id", "time"]).copy()
    forty_frames["yards_from_start"] = forty_frames["x"] - forty_frames.groupby("event_id")["x"].transform("first")
    forty_frames["seconds_elapsed"] = (
        forty_frames["time"] - forty_frames.groupby("event_id")["time"].transform("min")
    ).dt.total_seconds()
    forty_frames["speed_mph"] = forty_frames["s"] * (3600 / 1760)

    mo.md(
        f"**Forty data ready:** {len(forty_attempts):,} attempts "
        f"({forty_attempts['nfl_id'].nunique()} players), {len(forty_frames):,} player frames."
    )
    return forty_attempts, forty_frames


@app.cell
def plot_forty_vs_peak_speed(alt, forty_attempts):

    _position_legend = alt.selection_point(fields=["combine_position"], bind="legend")

    _tooltip = [
        alt.Tooltip("display_name:N", title="Player"),
        alt.Tooltip("nfl_position:N", title="Roster pos"),
        alt.Tooltip("combine_position:N", title="Group"),
        alt.Tooltip("attempt:Q", title="Attempt"),
        alt.Tooltip("forty:Q", title="Official 40 (s)", format=".2f"),
        alt.Tooltip("ten_yd_split:Q", title="10-yd split (s)", format=".2f"),
        alt.Tooltip("peak_speed_mph:Q", title="Peak speed (mph)", format=".1f"),
    ]

    _base = alt.Chart(forty_attempts).encode(
        x=alt.X("forty:Q", title="Official 40-yard dash time (s, lower = faster)", scale=alt.Scale(zero=False)),
        y=alt.Y("peak_speed_mph:Q", title="Peak tracking speed (mph)", scale=alt.Scale(zero=False)),
    )

    _visible = _base.mark_circle(size=70).encode(
        color=alt.Color("combine_position:N", title="Position group"),
        opacity=alt.condition(_position_legend, alt.value(0.85), alt.value(0.1)),
    )
    _hit = _base.mark_circle(size=320, opacity=0.001).encode(tooltip=_tooltip)

    (_visible + _hit).add_params(_position_legend).properties(
        width="container",
        height=380,
        title="Official 40 time vs. peak tracking speed (click legend to isolate position groups)",
    )

    return


@app.cell
def build_player_team_colors(mo, pd, project_root):

    # Map each player to a representative team (most frequent team_abbr in player_play) and team color.
    _pp_team = pd.read_csv(
        project_root / "data/player_play.csv",
        usecols=["nfl_id", "team_abbr"],
    ).dropna(subset=["nfl_id", "team_abbr"])
    _pp_team = _pp_team[_pp_team["team_abbr"].astype(str).str.strip() != ""]

    _player_team = (
        _pp_team.groupby(["nfl_id", "team_abbr"])
        .size()
        .reset_index(name="n_rows")
        .sort_values(["nfl_id", "n_rows"], ascending=[True, False])
        .drop_duplicates("nfl_id")
        [["nfl_id", "team_abbr"]]
    )

    _team_colors = pd.read_csv(
        project_root / "data/teams_colors_logos.csv",
        usecols=["team_abbr", "team_color"],
    ).drop_duplicates("team_abbr")

    player_team_colors = _player_team.merge(_team_colors, on="team_abbr", how="left")
    player_team_colors["team_color"] = player_team_colors["team_color"].fillna("#888888")

    mo.md(f"**Player->team color map:** {len(player_team_colors):,} players mapped (most-frequent `team_abbr` from `player_play.csv` + `team_color` from `teams_colors_logos.csv`).")

    return (player_team_colors,)


@app.cell
def plot_forty_speed_curves(alt, forty_frames):
    _ff_curve = forty_frames.loc[forty_frames["yards_from_start"].between(0, 40)].copy()
    _ff_curve["yard_bin"] = (_ff_curve["yards_from_start"] // 1).astype(int)

    forty_speed_curves = (
        _ff_curve.groupby(["combine_position", "yard_bin"], as_index=False)
        .agg(mean_speed_mph=("speed_mph", "mean"))
    )

    _speed_legend = alt.selection_point(fields=["combine_position"], bind="legend")

    alt.Chart(forty_speed_curves).mark_line(point=True, strokeWidth=2.5).encode(
        x=alt.X("yard_bin:Q", title="Yards from start (0–40 yd)", scale=alt.Scale(domain=[0, 40])),
        y=alt.Y("mean_speed_mph:Q", title="Mean speed (mph)", scale=alt.Scale(zero=False)),
        color=alt.Color("combine_position:N", title="Position group"),
        opacity=alt.condition(_speed_legend, alt.value(1.0), alt.value(0.15)),
        tooltip=[
            alt.Tooltip("combine_position:N", title="Group"),
            alt.Tooltip("yard_bin:Q", title="Yard bin"),
            alt.Tooltip("mean_speed_mph:Q", title="Mean speed (mph)", format=".1f"),
        ],
    ).add_params(_speed_legend).properties(
        width="container",
        height=380,
        title="Average speed curve across the 40 yards by position group",
    )


@app.cell
def plot_forty_attempt_consistency(
    alt,
    forty_attempts,
    pd,
    player_team_colors,
):

    _att_piv = (
        forty_attempts.loc[forty_attempts["attempt"].isin([1, 2])]
        .pivot(index=["nfl_id", "display_name"], columns="attempt", values="peak_speed_mph")
        .dropna()
        .rename(columns={1: "attempt_1_mph", 2: "attempt_2_mph"})
        .reset_index()
    )
    _att_piv = _att_piv.merge(player_team_colors[["nfl_id", "team_abbr", "team_color"]], on="nfl_id", how="left")
    _att_piv["team_abbr"] = _att_piv["team_abbr"].fillna("Unknown")
    _att_piv["team_color"] = _att_piv["team_color"].fillna("#888888")

    _axis_min = float(min(_att_piv["attempt_1_mph"].min(), _att_piv["attempt_2_mph"].min()) - 0.5)
    _axis_max = float(max(_att_piv["attempt_1_mph"].max(), _att_piv["attempt_2_mph"].max()) + 0.5)

    _color_domain = sorted(_att_piv["team_abbr"].dropna().astype(str).unique().tolist())
    _team_color_map = dict(zip(_att_piv["team_abbr"].astype(str), _att_piv["team_color"].astype(str)))
    _color_range = [_team_color_map.get(_t, "#888888") for _t in _color_domain]

    _tooltip = [
        alt.Tooltip("display_name:N", title="Player"),
        alt.Tooltip("team_abbr:N", title="Team"),
        alt.Tooltip("attempt_1_mph:Q", title="Attempt 1 (mph)", format=".2f"),
        alt.Tooltip("attempt_2_mph:Q", title="Attempt 2 (mph)", format=".2f"),
    ]

    _base = alt.Chart(_att_piv).encode(
        x=alt.X("attempt_1_mph:Q", title="Attempt 1 peak speed (mph)", scale=alt.Scale(domain=[_axis_min, _axis_max])),
        y=alt.Y("attempt_2_mph:Q", title="Attempt 2 peak speed (mph)", scale=alt.Scale(domain=[_axis_min, _axis_max])),
    )

    _visible = _base.mark_circle(size=60, opacity=0.7).encode(
        color=alt.Color("team_abbr:N", scale=alt.Scale(domain=_color_domain, range=_color_range), legend=None),
    )
    _hit = _base.mark_circle(size=300, opacity=0.001).encode(tooltip=_tooltip)

    _diagonal = (
        alt.Chart(pd.DataFrame({"x": [_axis_min, _axis_max], "y": [_axis_min, _axis_max]}))
        .mark_line(strokeDash=[5, 5], color="gray")
        .encode(x="x:Q", y="y:Q")
    )

    (_diagonal + _visible + _hit).properties(
        width="container",
        height=400,
        title="Attempt 1 vs. Attempt 2 peak speed (dashed line = identical runs; color = team)",
    )

    return


@app.cell
def prepare_pass_pro_data(combine_tracking, mo, pd, players, project_root):
    pass_pro_results = pd.read_csv(
        project_root / "data" / "combine_results.csv",
        usecols=["nfl_id", "short_shuttle", "three_cone", "ten_yd_split", "forty", "combine_weight"],
    ).merge(
        players[["nfl_id", "display_name", "nfl_position"]],
        on="nfl_id",
        how="inner",
        validate="one_to_one",
    )
    pass_pro_results = pass_pro_results.loc[pass_pro_results["nfl_position"].isin(["T", "G", "C"])]

    pass_pro_frames = (
        combine_tracking.loc[
            combine_tracking["drill_name"].isin(["PASS_PRO_MIRROR_DRILL", "PASS_PRO-MIRROR_DRILL"])
            & (combine_tracking["entity_type"] == "PLAYER")
        ]
        .merge(
            pass_pro_results[["nfl_id", "display_name", "nfl_position"]],
            on="nfl_id",
            how="left",
            validate="many_to_one",
        )
        .sort_values(["event_id", "time"])
        .copy()
    )

    pass_pro_frames["seconds_elapsed"] = (
        pass_pro_frames["time"] - pass_pro_frames.groupby("event_id")["time"].transform("min")
    ).dt.total_seconds()
    pass_pro_frames["lat_offset_y"] = pass_pro_frames["y"] - pass_pro_frames.groupby("event_id")["y"].transform("first")
    pass_pro_frames["downfield_offset_x"] = pass_pro_frames["x"] - pass_pro_frames.groupby("event_id")["x"].transform("first")
    pass_pro_frames["speed_mph"] = pass_pro_frames["s"] * (3600 / 1760)

    _summary_rows = []
    for _eid, _g in pass_pro_frames.groupby("event_id"):
        _w = _g.loc[_g["seconds_elapsed"] <= 6.0]
        _summary_rows.append({
            "event_id": _eid,
            "nfl_id": _g["nfl_id"].iloc[0],
            "display_name": _g["display_name"].iloc[0],
            "nfl_position": _g["nfl_position"].iloc[0],
            "draft_year": _g["draft_year"].iloc[0],
            "dur_s": _g["seconds_elapsed"].max(),
            "lat_travel_6s": _w["y"].diff().abs().sum(),
            "lat_range_6s": _w["y"].max() - _w["y"].min(),
            "backward_drop_6s": _w["x"].iloc[0] - _w["x"].min(),
            "mean_speed_6s": _w["s"].mean(),
        })

    pass_pro_summary = pd.DataFrame(_summary_rows).merge(
        pass_pro_results[["nfl_id", "short_shuttle", "three_cone", "ten_yd_split", "forty"]],
        on="nfl_id",
        how="left",
        validate="one_to_one",
    )

    mo.vstack([
        mo.md(
            f"**Pass-pro mirror data:** {len(pass_pro_summary)} OL ({pass_pro_summary['nfl_position'].value_counts().to_dict()}), "
            f"{len(pass_pro_frames):,} frames. Both name spellings included. Metrics `*_6s` use the fixed 0–6s window."
        ),
        mo.ui.table(pass_pro_summary.head(20)),
    ])
    return pass_pro_frames, pass_pro_summary


@app.cell
def pass_pro_player_dropdown(mo, pass_pro_summary):
    _dropdown_options = {
        f"{_r.display_name} ({_r.nfl_position}, {_r.draft_year})": _r.nfl_id
        for _r in pass_pro_summary.sort_values(["nfl_position", "display_name"]).itertuples()
    }

    pass_pro_player_dropdown = mo.ui.dropdown(
        options=_dropdown_options,
        value=next(iter(_dropdown_options)),
        label="Select an OL player",
    )
    pass_pro_player_dropdown
    return (pass_pro_player_dropdown,)


@app.cell
def plot_pass_pro_lateral_time(
    alt,
    pass_pro_frames,
    pass_pro_player_dropdown,
    pd,
):
    _pp_sel_id = pass_pro_player_dropdown.value
    _pp_sel = pass_pro_frames.loc[pass_pro_frames["nfl_id"] == _pp_sel_id]
    _pp_name = _pp_sel["display_name"].iloc[0]

    _pp_line = alt.Chart(_pp_sel).mark_line(strokeWidth=2.5, color="#4C78A8").encode(
        x=alt.X("seconds_elapsed:Q", title="Seconds from start of tracking sequence"),
        y=alt.Y("lat_offset_y:Q", title="Lateral offset from start (yards)", scale=alt.Scale(zero=False)),
    )
    _pp_pts = alt.Chart(_pp_sel).mark_circle(size=30).encode(
        x="seconds_elapsed:Q",
        y="lat_offset_y:Q",
        color=alt.Color("seconds_elapsed:Q", title="Time (s)", scale=alt.Scale(scheme="viridis")),
        tooltip=[
            alt.Tooltip("seconds_elapsed:Q", title="Time (s)", format=".1f"),
            alt.Tooltip("lat_offset_y:Q", title="Lateral offset (yds)", format=".2f"),
            alt.Tooltip("speed_mph:Q", title="Speed (mph)", format=".1f"),
            alt.Tooltip("dir:Q", title="Motion direction (deg)", format=".0f"),
        ],
    )
    _pp_rule = alt.Chart(pd.DataFrame({"x": [6.0]})).mark_rule(strokeDash=[5, 5], color="gray").encode(x="x:Q")

    (_pp_line + _pp_pts + _pp_rule).properties(
        width="container",
        height=340,
        title=f"{_pp_name}: lateral mirror swings over time (dashed line = 6s)",
    )


@app.cell
def plot_pass_pro_footprint(alt, pass_pro_frames, pass_pro_player_dropdown):
    _pp_sel_id = pass_pro_player_dropdown.value
    _pp_sel = pass_pro_frames.loc[pass_pro_frames["nfl_id"] == _pp_sel_id]
    _pp_name = _pp_sel["display_name"].iloc[0]

    _pp_foot_line = alt.Chart(_pp_sel).mark_line(color="gray", opacity=0.35).encode(
        x="x:Q", y="y:Q",
    )
    _pp_foot_pts = alt.Chart(_pp_sel).mark_circle(size=40).encode(
        x=alt.X("x:Q", title="Downfield position x (yards)", scale=alt.Scale(domain=[42, 52])),
        y=alt.Y("y:Q", title="Lateral position y (yards)", scale=alt.Scale(domain=[22, 32])),
        color=alt.Color("seconds_elapsed:Q", title="Time (s)", scale=alt.Scale(scheme="viridis")),
        tooltip=[
            alt.Tooltip("seconds_elapsed:Q", title="Time (s)", format=".1f"),
            alt.Tooltip("x:Q", title="x (yds)", format=".2f"),
            alt.Tooltip("y:Q", title="y (yds)", format=".2f"),
            alt.Tooltip("speed_mph:Q", title="Speed (mph)", format=".1f"),
        ],
    )

    (_pp_foot_line + _pp_foot_pts).properties(
        width=480,
        height=420,
        title=f"{_pp_name}: top-down footprint (color shows sequence: purple → yellow)",
    )


@app.cell
def plot_pass_pro_vs_shuttle(alt, pass_pro_summary):

    _pp_ss = pass_pro_summary.dropna(subset=["short_shuttle"])
    _pp_r = _pp_ss["lat_travel_6s"].corr(_pp_ss["short_shuttle"])

    _pp_legend = alt.selection_point(fields=["nfl_position"], bind="legend")

    _tooltip = [
        alt.Tooltip("display_name:N", title="Player"),
        alt.Tooltip("nfl_position:N", title="Position"),
        alt.Tooltip("draft_year:N", title="Draft year"),
        alt.Tooltip("short_shuttle:Q", title="Short shuttle (s)", format=".2f"),
        alt.Tooltip("three_cone:Q", title="3-cone (s)", format=".2f"),
        alt.Tooltip("lat_travel_6s:Q", title="Lateral travel 6s (yds)", format=".2f"),
        alt.Tooltip("backward_drop_6s:Q", title="Backward drop 6s (yds)", format=".2f"),
    ]

    _base = alt.Chart(_pp_ss).encode(
        x=alt.X("short_shuttle:Q", title="Official 5-10-5 short shuttle (s, lower = faster)", scale=alt.Scale(zero=False)),
        y=alt.Y("lat_travel_6s:Q", title="Lateral distance shuffled in first 6s (yards)", scale=alt.Scale(zero=False)),
    )

    _visible = _base.mark_circle(size=75).encode(
        color=alt.Color("nfl_position:N", title="OL position"),
        opacity=alt.condition(_pp_legend, alt.value(0.85), alt.value(0.12)),
    )
    _hit = _base.mark_circle(size=320, opacity=0.001).encode(tooltip=_tooltip)

    (_visible + _hit).add_params(_pp_legend).properties(
        width="container",
        height=380,
        title=f"Lateral travel vs. short shuttle (n={len(_pp_ss)} opt-in players, r={_pp_r:.2f} — weak)",
    )

    return


@app.cell
def prepare_wr_pass_forward_windows(mo, pd, players, project_root):

    _wr_ids = set(players.loc[players["nfl_position"] == "WR", "nfl_id"])

    _wr_targeted = pd.read_csv(
        project_root / "data/player_play.csv",
        usecols=[
            "game_id", "play_id", "nfl_id", "target", "pass_result",
            "route_ran", "lined_up_position", "play_direction", "team_abbr",
        ],
    )
    _wr_targeted = _wr_targeted.loc[
        _wr_targeted["nfl_id"].isin(_wr_ids) & (_wr_targeted["target"] == True),
        ["game_id", "play_id", "nfl_id", "route_ran", "pass_result", "lined_up_position", "play_direction", "team_abbr"],
    ].drop_duplicates(["game_id", "play_id", "nfl_id"])

    _target_keys = _wr_targeted[["game_id", "play_id", "nfl_id"]]

    _usecols = ["game_id", "play_id", "nfl_id", "time", "x", "y", "s", "a", "dis", "o", "dir", "event"]
    _parts = []
    for _yr in (2023, 2024, 2025):
        _chunks = []
        for _chunk in pd.read_csv(
            project_root / f"data/game_tracking_{_yr}.csv",
            usecols=_usecols,
            parse_dates=["time"],
            chunksize=500000,
        ):
            _chunk = _chunk[_chunk["nfl_id"].isin(_wr_ids)]
            _chunk = _chunk.merge(_target_keys, on=["game_id", "play_id", "nfl_id"], how="inner")
            if len(_chunk):
                _chunks.append(_chunk)
        if _chunks:
            _yr_df = pd.concat(_chunks, ignore_index=True)
            _yr_df["season"] = _yr
            _parts.append(_yr_df)
        del _chunks

    _wr_track = pd.concat(_parts, ignore_index=True)
    del _parts

    _anchor = (
        _wr_track.loc[
            _wr_track["event"] == "pass_forward",
            ["game_id", "play_id", "nfl_id", "time"],
        ]
        .sort_values("time")
        .drop_duplicates(["game_id", "play_id", "nfl_id"])
        .rename(columns={"time": "t_anchor"})
    )

    # Anchor-frame position for relative features
    _anchor_frame = (
        _wr_track.loc[_wr_track["event"] == "pass_forward", ["game_id", "play_id", "nfl_id", "time", "x", "y", "s"]]
        .sort_values("time")
        .drop_duplicates(["game_id", "play_id", "nfl_id"])
        .rename(columns={"time": "t_anchor_check", "x": "x_anchor", "y": "y_anchor", "s": "s_anchor"})
    )
    _anchor = _anchor.merge(_anchor_frame.drop(columns=["t_anchor_check"]), on=["game_id", "play_id", "nfl_id"], how="left")

    _n_targeted = len(_wr_targeted)
    _n_with_anchor = len(_anchor)
    _n_missing_anchor = _n_targeted - _n_with_anchor

    _wr_ev = _wr_track.merge(_anchor, on=["game_id", "play_id", "nfl_id"], how="inner")
    _wr_ev["t_rel_sec"] = (_wr_ev["time"] - _wr_ev["t_anchor"]).dt.total_seconds()
    # Entire play (no +/-2s window filter)
    _wr_ev["t_rel_bin"] = _wr_ev["t_rel_sec"].round(1)
    _wr_ev["dist_from_anchor_yd"] = ((_wr_ev["x"] - _wr_ev["x_anchor"]) ** 2 + (_wr_ev["y"] - _wr_ev["y_anchor"]) ** 2) ** 0.5

    _wr_meta = _wr_targeted.merge(
        players[["nfl_id", "display_name", "draft_year"]],
        on="nfl_id",
        how="left",
    )
    _wr_ev = _wr_ev.merge(_wr_meta, on=["game_id", "play_id", "nfl_id"], how="left")

    wr_targeted_plays = _wr_meta.copy()
    wr_pass_forward_windows = _wr_ev

    _wr_cov2 = (
        wr_pass_forward_windows.drop_duplicates(["game_id", "play_id", "nfl_id", "t_rel_bin"])
        .groupby("t_rel_bin")
        .size()
        .rename("n_player_plays")
        .reset_index()
    )
    wr_pf_coverage = _wr_cov2

    _event_counts = (
        wr_pass_forward_windows.loc[wr_pass_forward_windows["event"].notna(), ["game_id", "play_id", "nfl_id", "event", "t_rel_sec"]]
        .groupby("event")
        .agg(
            n_rows=("event", "size"),
            median_t_rel_sec=("t_rel_sec", "median"),
            min_t_rel_sec=("t_rel_sec", "min"),
            max_t_rel_sec=("t_rel_sec", "max"),
        )
        .reset_index()
    )
    _event_nplays = (
        wr_pass_forward_windows.loc[wr_pass_forward_windows["event"].notna(), ["game_id", "play_id", "nfl_id", "event"]]
        .drop_duplicates()
        .groupby("event")
        .size()
        .rename("n_player_plays")
        .reset_index()
    )
    wr_pf_event_summary = _event_counts.merge(_event_nplays, on="event", how="left").sort_values(["median_t_rel_sec", "event"]).reset_index(drop=True)

    mo.vstack([
        mo.md(
            f"""
    **WR targeted pass_forward windows (all 3 seasons) — entire play**

    - WRs in `players.csv`: **{len(_wr_ids)}**
    - Targeted WR player-plays (`player_play.target == True`): **{_n_targeted:,}** (unique WRs: **{_wr_targeted['nfl_id'].nunique()}**)
    - With `pass_forward` anchor in tracking: **{_n_with_anchor:,}** (missing anchor: **{_n_missing_anchor:,}**; dropped)
    - Window: **entire play** (centered on `pass_forward`, `t_rel_sec = 0` = release frame; negative = before release, positive = after)
    - Tracking rows (full plays, anchored): **{len(wr_pass_forward_windows):,}** (2023/2024/2025 combined)
    - Unique event types in these plays: **{wr_pass_forward_windows['event'].nunique(dropna=True)}**
    - Lined-up positions in cohort: {_wr_targeted['lined_up_position'].value_counts().to_dict()}
    """
        ),
        mo.md("**Event summary (all unique events, full plays; timing relative to pass_forward):**"),
        mo.ui.table(wr_pf_event_summary),
    ])

    return wr_pass_forward_windows, wr_targeted_plays


@app.cell
def wr_trace_player_dropdown(mo, wr_pass_forward_windows, wr_targeted_plays):

    _wr_player_opts = (
        wr_targeted_plays.merge(
            wr_pass_forward_windows[["game_id", "play_id", "nfl_id"]].drop_duplicates(),
            on=["game_id", "play_id", "nfl_id"],
            how="inner",
        )
        .groupby(["nfl_id", "display_name"])
        .size()
        .reset_index(name="n_plays")
        .sort_values(["display_name", "nfl_id"])
    )
    _wr_player_opts = {
        f"{_r.display_name} (nfl_id={int(_r.nfl_id)}, targeted plays={int(_r.n_plays)})": int(_r.nfl_id)
        for _r in _wr_player_opts.itertuples()
    }

    wr_trace_player_dropdown = mo.ui.dropdown(
        options=_wr_player_opts,
        value=next(iter(_wr_player_opts)),
        label="WR player (targeted plays with pass_forward)",
    )
    wr_trace_player_dropdown

    return (wr_trace_player_dropdown,)


@app.cell
def wr_trace_play_dropdown(
    mo,
    wr_pass_forward_windows,
    wr_trace_player_dropdown,
):

    _wr_sel_nid = wr_trace_player_dropdown.value
    _wr_sel_name = wr_trace_player_dropdown.selected_key

    _wr_plays = (
        wr_pass_forward_windows.loc[wr_pass_forward_windows["nfl_id"] == _wr_sel_nid, [
            "game_id", "play_id", "season", "route_ran", "pass_result", "lined_up_position"
        ]]
        .drop_duplicates(["game_id", "play_id"])
        .sort_values(["season", "game_id", "play_id"])
    )
    _wr_play_opts = {
        f"{int(_r.season)} g={int(_r.game_id)} p={int(_r.play_id)} | {(_r.lined_up_position or '')} route={(_r.route_ran or 'NA')} result={(_r.pass_result or 'NA')}": f"{int(_r.game_id)}|{int(_r.play_id)}"
        for _r in _wr_plays.itertuples()
    }

    wr_trace_play_dropdown = mo.ui.dropdown(
        options=_wr_play_opts,
        value=next(iter(_wr_play_opts)),
        label=f"Play for {_wr_sel_name}",
    )
    wr_trace_play_dropdown

    return (wr_trace_play_dropdown,)


@app.cell
def plot_wr_pass_forward_single_trace(
    alt,
    mo,
    pd,
    wr_pass_forward_windows,
    wr_trace_play_dropdown,
    wr_trace_player_dropdown,
):

    _wr_gid, _wr_pid = [int(_x) for _x in wr_trace_play_dropdown.value.split("|")]
    _wr_nid = wr_trace_player_dropdown.value

    _wr_trace = wr_pass_forward_windows.loc[
        (wr_pass_forward_windows["nfl_id"] == _wr_nid)
        & (wr_pass_forward_windows["game_id"] == _wr_gid)
        & (wr_pass_forward_windows["play_id"] == _wr_pid)
    ].sort_values("time").copy()
    _wr_trace["speed_mph"] = _wr_trace["s"] * (3600 / 1760)

    _wr_meta_row = _wr_trace.iloc[0]
    _wr_title = (
        f"{_wr_meta_row['display_name']} | season {int(_wr_meta_row['season'])} game {_wr_gid} play {_wr_pid} | "
        f"{_wr_meta_row['lined_up_position']} route={_wr_meta_row['route_ran']} pass_result={_wr_meta_row['pass_result']}"
    )

    _wr_speed = alt.Chart(_wr_trace).mark_line(color="#4C78A8", strokeWidth=2).encode(
        x=alt.X("t_rel_sec:Q", title="Seconds relative to pass_forward (0 = release)"),
        y=alt.Y("speed_mph:Q", title="Speed (mph)"),
        tooltip=[
            alt.Tooltip("t_rel_sec:Q", title="t_rel (s)", format=".2f"),
            alt.Tooltip("speed_mph:Q", title="speed (mph)", format=".2f"),
            alt.Tooltip("a:Q", title="accel (yd/s^2)", format=".2f"),
            alt.Tooltip("dist_from_anchor_yd:Q", title="dist from release pos (yd)", format=".2f"),
            alt.Tooltip("event:N", title="event"),
        ],
    )

    _wr_zero = alt.Chart(pd.DataFrame({"t_rel_sec": [0.0]})).mark_rule(
        color="#E45756", strokeDash=[5, 4], strokeWidth=2
    ).encode(x="t_rel_sec:Q")

    _wr_events = _wr_trace.loc[_wr_trace["event"].notna(), ["t_rel_sec", "speed_mph", "a", "dist_from_anchor_yd", "event"]].copy()
    _wr_event_rules = alt.Chart(_wr_events).mark_rule(strokeDash=[3, 3], strokeWidth=1.5).encode(
        x="t_rel_sec:Q",
        color=alt.Color("event:N", title="Event (all unique in play)", legend=alt.Legend(columns=2)),
        tooltip=[
            alt.Tooltip("event:N", title="event"),
            alt.Tooltip("t_rel_sec:Q", title="t_rel (s)", format=".2f"),
            alt.Tooltip("speed_mph:Q", title="speed (mph)", format=".2f"),
        ],
    )
    _wr_event_pts = alt.Chart(_wr_events).mark_point(filled=True, size=70).encode(
        x="t_rel_sec:Q",
        y="speed_mph:Q",
        color=alt.Color("event:N", title="Event (all unique in play)", legend=alt.Legend(columns=2)),
        tooltip=[
            alt.Tooltip("event:N", title="event"),
            alt.Tooltip("t_rel_sec:Q", title="t_rel (s)", format=".2f"),
            alt.Tooltip("speed_mph:Q", title="speed (mph)", format=".2f"),
            alt.Tooltip("a:Q", title="accel (yd/s^2)", format=".2f"),
            alt.Tooltip("dist_from_anchor_yd:Q", title="dist from release pos (yd)", format=".2f"),
        ],
    )
    _wr_event_labels = alt.Chart(_wr_events).mark_text(dy=-10, fontSize=9).encode(
        x="t_rel_sec:Q",
        y="speed_mph:Q",
        text="event:N",
        color=alt.Color("event:N", title="Event (all unique in play)", legend=alt.Legend(columns=2)),
    )

    mo.vstack([
        mo.md(
            f"**Single targeted WR trace around pass_forward (entire play):** {_wr_title}  \n"
            "Red dashed line = `pass_forward` anchor (t=0). Colored rules/points/labels mark **all unique events** in this play."
        ),
        (_wr_event_rules + _wr_speed + _wr_zero + _wr_event_pts + _wr_event_labels).properties(
            width="container", height=360, title="Speed vs. time relative to pass_forward (entire play)"
        ),
    ])

    return


@app.cell
def plot_wr_pass_forward_aggregate_profile(
    alt,
    mo,
    pd,
    wr_pass_forward_windows,
):

    _wr_prof = (
        wr_pass_forward_windows
        .groupby("t_rel_bin")
        .agg(
            median_s=("s", "median"),
            mean_s=("s", "mean"),
            p25_s=("s", lambda x: x.quantile(0.25)),
            p75_s=("s", lambda x: x.quantile(0.75)),
            median_dist=("dist_from_anchor_yd", "median"),
            p25_dist=("dist_from_anchor_yd", lambda x: x.quantile(0.25)),
            p75_dist=("dist_from_anchor_yd", lambda x: x.quantile(0.75)),
        )
        .reset_index()
    )
    _wr_cov = (
        wr_pass_forward_windows.drop_duplicates(["game_id", "play_id", "nfl_id", "t_rel_bin"])
        .groupby("t_rel_bin")
        .size()
        .rename("n_player_plays")
        .reset_index()
    )
    _wr_prof = _wr_prof.merge(_wr_cov, on="t_rel_bin", how="left")
    for _c in ["median_s", "mean_s", "p25_s", "p75_s"]:
        _wr_prof[_c + "_mph"] = _wr_prof[_c] * (3600 / 1760)

    _wr_band = alt.Chart(_wr_prof).mark_area(opacity=0.2, color="#4C78A8").encode(
        x=alt.X("t_rel_bin:Q", title="Seconds relative to pass_forward (0 = release)"),
        y=alt.Y("p25_s_mph:Q", title="Speed (mph)"),
        y2="p75_s_mph:Q",
    )
    _wr_med = alt.Chart(_wr_prof).mark_line(color="#4C78A8", strokeWidth=2.5).encode(
        x="t_rel_bin:Q",
        y=alt.Y("median_s_mph:Q", title="Speed (mph)"),
        tooltip=[
            alt.Tooltip("t_rel_bin:Q", title="t_rel (s)", format=".1f"),
            alt.Tooltip("median_s_mph:Q", title="median speed (mph)", format=".2f"),
            alt.Tooltip("p25_s_mph:Q", title="p25 speed (mph)", format=".2f"),
            alt.Tooltip("p75_s_mph:Q", title="p75 speed (mph)", format=".2f"),
            alt.Tooltip("n_player_plays:Q", title="n player-plays"),
        ],
    )
    _wr_zero = alt.Chart(pd.DataFrame({"t_rel_bin": [0.0]})).mark_rule(color="#E45756", strokeDash=[5, 4], strokeWidth=2).encode(x="t_rel_bin:Q")

    _speed_chart = (_wr_band + _wr_med + _wr_zero).properties(
        width="container", height=300,
        title=alt.TitleParams(
            text="WR speed before/after pass_forward (targeted plays, all 3 seasons, entire play)",
            subtitle=["Median line with IQR band; vertical red line = pass_forward (release).", f"n={wr_pass_forward_windows[['game_id','play_id','nfl_id']].drop_duplicates().shape[0]:,} targeted WR player-plays with anchor."],
        ),
    )

    _wr_band_d = alt.Chart(_wr_prof).mark_area(opacity=0.2, color="#72B7B2").encode(
        x=alt.X("t_rel_bin:Q", title="Seconds relative to pass_forward (0 = release)"),
        y=alt.Y("p25_dist:Q", title="Distance from release-frame position (yd)"),
        y2="p75_dist:Q",
    )
    _wr_med_d = alt.Chart(_wr_prof).mark_line(color="#72B7B2", strokeWidth=2.5).encode(
        x="t_rel_bin:Q",
        y="median_dist:Q",
        tooltip=[
            alt.Tooltip("t_rel_bin:Q", title="t_rel (s)", format=".1f"),
            alt.Tooltip("median_dist:Q", title="median dist (yd)", format=".2f"),
            alt.Tooltip("p25_dist:Q", title="p25 dist", format=".2f"),
            alt.Tooltip("p75_dist:Q", title="p75 dist", format=".2f"),
            alt.Tooltip("n_player_plays:Q", title="n player-plays"),
        ],
    )
    _dist_chart = (_wr_band_d + _wr_med_d + _wr_zero).properties(
        width="container", height=260,
        title="Distance from release-frame position (median + IQR)",
    )

    _cov_chart = alt.Chart(_wr_prof).mark_bar(color="#999999").encode(
        x=alt.X("t_rel_bin:Q", title="Seconds relative to pass_forward (0 = release)"),
        y=alt.Y("n_player_plays:Q", title="Player-plays in bin"),
        tooltip=[alt.Tooltip("t_rel_bin:Q", title="t_rel (s)", format=".1f"), alt.Tooltip("n_player_plays:Q", title="n player-plays")],
    ).properties(width="container", height=120, title="Coverage (player-plays contributing per 0.1s bin)")

    mo.vstack([_speed_chart, _dist_chart, _cov_chart])

    return


@app.cell
def plot_wr_pass_forward_by_route(alt, pd, wr_pass_forward_windows):

    _top_routes = (
        wr_pass_forward_windows[["game_id", "play_id", "nfl_id", "route_ran"]]
        .drop_duplicates()
        ["route_ran"]
        .value_counts()
        .head(8)
        .index
        .tolist()
    )
    _wr_route = wr_pass_forward_windows.loc[wr_pass_forward_windows["route_ran"].isin(_top_routes)].copy()

    _wr_route_prof = (
        _wr_route.groupby(["route_ran", "t_rel_bin"])
        .agg(
            median_s=("s", "median"),
            p25_s=("s", lambda x: x.quantile(0.25)),
            p75_s=("s", lambda x: x.quantile(0.75)),
        )
        .reset_index()
    )
    _wr_route_n = (
        _wr_route.drop_duplicates(["game_id", "play_id", "nfl_id", "route_ran"])
        .groupby("route_ran")
        .size()
        .rename("n_plays")
        .reset_index()
    )
    _wr_route_prof = _wr_route_prof.merge(_wr_route_n, on="route_ran", how="left")
    _wr_route_prof["route_label"] = _wr_route_prof["route_ran"] + " (n=" + _wr_route_prof["n_plays"].astype(str) + ")"
    _wr_route_prof["median_s_mph"] = _wr_route_prof["median_s"] * (3600 / 1760)

    _wr_route_sel = alt.selection_point(fields=["route_label"], bind="legend")

    _wr_route_lines = alt.Chart(_wr_route_prof).mark_line(strokeWidth=2).encode(
        x=alt.X("t_rel_bin:Q", title="Seconds relative to pass_forward (0 = release)"),
        y=alt.Y("median_s_mph:Q", title="Median speed (mph)"),
        color=alt.Color("route_label:N", title="Route (top 8 by targeted volume)"),
        opacity=alt.condition(_wr_route_sel, alt.value(0.9), alt.value(0.12)),
        tooltip=[
            alt.Tooltip("route_label:N", title="Route"),
            alt.Tooltip("t_rel_bin:Q", title="t_rel (s)", format=".1f"),
            alt.Tooltip("median_s_mph:Q", title="median speed (mph)", format=".2f"),
            alt.Tooltip("n_plays:Q", title="targeted plays"),
        ],
    ).add_params(_wr_route_sel)

    _wr_zero = alt.Chart(pd.DataFrame({"t_rel_bin": [0.0]})).mark_rule(color="#E45756", strokeDash=[5, 4], strokeWidth=2).encode(x="t_rel_bin:Q")

    (_wr_route_lines + _wr_zero).properties(
        width="container",
        height=380,
        title=alt.TitleParams(
            text="Median WR speed before/after pass_forward by route (top 8 routes, targeted plays, entire play)",
            subtitle=["Click legend to isolate a route. Same targeted-WR cohort; n shown per route.", "Routes differ in depth/timing, so post-release speed profiles are not directly comparable without context."],
        ),
    )

    return


@app.cell
def plot_wr_pass_forward_player_route_speed(
    alt,
    mo,
    pd,
    wr_pass_forward_windows,
    wr_trace_player_dropdown,
):

    _wr_nid = wr_trace_player_dropdown.value
    _wr_name = wr_trace_player_dropdown.selected_key

    _wr_p = wr_pass_forward_windows.loc[wr_pass_forward_windows["nfl_id"] == _wr_nid].copy()
    _wr_p["route_ran"] = _wr_p["route_ran"].fillna("Unknown")
    _wr_display = _wr_p["display_name"].iloc[0] if len(_wr_p) else str(_wr_name)

    _wr_route_n = (
        _wr_p.drop_duplicates(["game_id", "play_id", "nfl_id", "route_ran"])
        .groupby("route_ran")
        .size()
        .rename("n_plays")
        .reset_index()
    )
    _wr_prof = (
        _wr_p.groupby(["route_ran", "t_rel_bin"], as_index=False)
        .agg(mean_s=("s", "mean"))
        .merge(_wr_route_n, on="route_ran")
    )
    _wr_prof["route_label"] = _wr_prof["route_ran"] + " (n=" + _wr_prof["n_plays"].astype(str) + ")"
    _wr_prof["mean_s_mph"] = _wr_prof["mean_s"] * (3600 / 1760)

    _wr_route_sel = alt.selection_point(fields=["route_label"], bind="legend")

    _wr_lines = alt.Chart(_wr_prof).mark_line(strokeWidth=2).encode(
        x=alt.X("t_rel_bin:Q", title="Seconds relative to pass_forward (0 = release)"),
        y=alt.Y("mean_s_mph:Q", title="Mean speed (mph)"),
        color=alt.Color("route_label:N", title="Route (targeted plays)"),
        opacity=alt.condition(_wr_route_sel, alt.value(0.9), alt.value(0.12)),
        tooltip=[
            alt.Tooltip("route_label:N", title="Route"),
            alt.Tooltip("t_rel_bin:Q", title="t_rel (s)", format=".1f"),
            alt.Tooltip("mean_s_mph:Q", title="mean speed (mph)", format=".2f"),
            alt.Tooltip("n_plays:Q", title="targeted plays (route)"),
        ],
    ).add_params(_wr_route_sel)

    _wr_zero = alt.Chart(pd.DataFrame({"t_rel_bin": [0.0]})).mark_rule(
        color="#E45756", strokeDash=[5, 4], strokeWidth=2
    ).encode(x="t_rel_bin:Q")

    _total_plays = _wr_p[["game_id", "play_id", "nfl_id"]].drop_duplicates().shape[0]
    _n_routes = _wr_prof["route_ran"].nunique()

    _chart = (_wr_lines + _wr_zero).properties(
        width="container",
        height=380,
        title=alt.TitleParams(
            text=f"{_wr_display}: mean speed by route relative to pass_forward (entire play)",
            subtitle=[
                f"Targeted WR player-plays for selected player: n={_total_plays} across {_n_routes} routes. Click legend to isolate a route.",
                "Red dashed line = pass_forward (release, t=0) only. Coverage thins far from release because plays differ in length.",
            ],
        ),
    )

    mo.vstack([_chart])

    return


@app.cell
def wr_player_route_compare_dropdown(
    mo,
    wr_pass_forward_windows,
    wr_trace_player_dropdown,
):

    _wr_nid = wr_trace_player_dropdown.value
    _wr_sel_name = wr_trace_player_dropdown.selected_key

    _wr_routes = (
        wr_pass_forward_windows.loc[
            wr_pass_forward_windows["nfl_id"] == _wr_nid,
            ["game_id", "play_id", "nfl_id", "route_ran"],
        ].copy()
    )
    _wr_routes["route_ran"] = _wr_routes["route_ran"].fillna("Unknown")
    _wr_route_counts = (
        _wr_routes.drop_duplicates(["game_id", "play_id", "nfl_id", "route_ran"])
        .groupby("route_ran")
        .size()
        .reset_index(name="n_plays")
        .sort_values(["n_plays", "route_ran"], ascending=[False, True])
    )

    _wr_route_opts = {
        f"{_r.route_ran} (n={int(_r.n_plays)})": _r.route_ran
        for _r in _wr_route_counts.itertuples()
    }

    wr_player_route_compare_dropdown = mo.ui.dropdown(
        options=_wr_route_opts,
        value=next(iter(_wr_route_opts)),
        label=f"Route for {_wr_sel_name}",
    )
    # Displayed under the comparison chart (kept as a global for reactivity).
    None

    return (wr_player_route_compare_dropdown,)


@app.cell
def plot_wr_player_vs_all_wr_route_speed(
    alt,
    mo,
    pd,
    wr_pass_forward_windows,
    wr_player_route_compare_dropdown,
    wr_trace_player_dropdown,
):

    _wr_nid = wr_trace_player_dropdown.value
    _wr_sel_name = wr_trace_player_dropdown.selected_key
    _wr_route = wr_player_route_compare_dropdown.value

    _wr_base = wr_pass_forward_windows[["game_id", "play_id", "nfl_id", "display_name", "route_ran", "t_rel_bin", "s"]].copy()
    _wr_base["route_ran"] = _wr_base["route_ran"].fillna("Unknown")
    _wr_route_df = _wr_base.loc[_wr_base["route_ran"] == _wr_route].copy()

    _wr_p = _wr_route_df.loc[_wr_route_df["nfl_id"] == _wr_nid].copy()
    _wr_display = _wr_p["display_name"].iloc[0] if len(_wr_p) else str(_wr_sel_name)

    _wr_p_n = _wr_p[["game_id", "play_id", "nfl_id"]].drop_duplicates().shape[0]
    _wr_all_n = _wr_route_df[["game_id", "play_id", "nfl_id"]].drop_duplicates().shape[0]

    _wr_p_prof = (
        _wr_p.groupby("t_rel_bin", as_index=False)
        .agg(mean_s=("s", "mean"))
    )
    _wr_p_prof["series"] = f"{_wr_display} ({_wr_route}, n={_wr_p_n})"
    _wr_p_prof["n_plays"] = _wr_p_n

    _wr_all_prof = (
        _wr_route_df.groupby("t_rel_bin", as_index=False)
        .agg(mean_s=("s", "mean"))
    )
    _wr_all_prof["series"] = f"All WRs ({_wr_route}, n={_wr_all_n})"
    _wr_all_prof["n_plays"] = _wr_all_n

    _wr_prof = pd.concat([_wr_p_prof, _wr_all_prof], ignore_index=True)
    _wr_prof["mean_s_mph"] = _wr_prof["mean_s"] * (3600 / 1760)

    _wr_sel = alt.selection_point(fields=["series"], bind="legend")

    _wr_lines = alt.Chart(_wr_prof).mark_line(strokeWidth=2).encode(
        x=alt.X("t_rel_bin:Q", title="Seconds relative to pass_forward (0 = release)"),
        y=alt.Y("mean_s_mph:Q", title="Mean speed (mph)"),
        color=alt.Color("series:N", title="Series"),
        opacity=alt.condition(_wr_sel, alt.value(0.9), alt.value(0.12)),
        tooltip=[
            alt.Tooltip("series:N", title="Series"),
            alt.Tooltip("t_rel_bin:Q", title="t_rel (s)", format=".1f"),
            alt.Tooltip("mean_s_mph:Q", title="mean speed (mph)", format=".2f"),
            alt.Tooltip("n_plays:Q", title="targeted plays"),
        ],
    ).add_params(_wr_sel)

    _wr_zero = alt.Chart(pd.DataFrame({"t_rel_bin": [0.0]})).mark_rule(
        color="#E45756", strokeDash=[5, 4], strokeWidth=2
    ).encode(x="t_rel_bin:Q")

    _chart = (_wr_lines + _wr_zero).properties(
        width="container",
        height=380,
        title=alt.TitleParams(
            text=f"{_wr_display}: {_wr_route} vs all WR mean speed (entire play, targeted plays)",
            subtitle=[
                f"Selected player: n={_wr_p_n} targeted play(s) on {_wr_route}. All WRs baseline: n={_wr_all_n} targeted plays on {_wr_route} (includes selected player).",
                "Red dashed line = pass_forward (release, t=0) only. Coverage thins far from release because plays differ in length.",
            ],
        ),
    )

    mo.vstack([
        _chart,
        mo.hstack([wr_trace_player_dropdown, wr_player_route_compare_dropdown], justify="start", gap=1),
    ])

    return


@app.cell
def prepare_wr_release_vs_forty(
    combine_tracking,
    mo,
    player_team_colors,
    players,
    wr_pass_forward_windows,
):

    _forty = combine_tracking.loc[
        (combine_tracking["drill_name"] == "FORTY_YARD_DASH")
        & (combine_tracking["entity_type"] == "PLAYER"),
        ["nfl_id", "s"],
    ].copy()
    _wr_forty_peak = (
        _forty.groupby("nfl_id", as_index=False)
        .agg(forty_peak_yds=("s", "max"))
    )

    _release = wr_pass_forward_windows.loc[
        wr_pass_forward_windows["t_rel_sec"] == 0.0,
        ["game_id", "play_id", "nfl_id", "s"],
    ].copy()
    _wr_release = (
        _release.groupby("nfl_id", as_index=False)
        .agg(
            release_mean_yds=("s", "mean"),
            release_median_yds=("s", "median"),
            release_sd_yds=("s", "std"),
            n_release_plays=("s", "size"),
        )
    )

    _wr_targeted_ids = set(wr_pass_forward_windows["nfl_id"].unique())
    _wr_forty_ids = set(_wr_forty_peak["nfl_id"].unique()) & set(players.loc[players["nfl_position"] == "WR", "nfl_id"])
    _wr_overlap_ids = _wr_targeted_ids & _wr_forty_ids

    wr_release_vs_forty = (
        _wr_release.merge(_wr_forty_peak[["nfl_id", "forty_peak_yds"]], on="nfl_id", how="inner")
        .merge(players[["nfl_id", "display_name", "nfl_position"]], on="nfl_id", how="left")
        .merge(player_team_colors[["nfl_id", "team_abbr", "team_color"]], on="nfl_id", how="left")
    )
    wr_release_vs_forty["team_abbr"] = wr_release_vs_forty["team_abbr"].fillna("Unknown")
    wr_release_vs_forty["team_color"] = wr_release_vs_forty["team_color"].fillna("#888888")
    wr_release_vs_forty["release_mean_mph"] = wr_release_vs_forty["release_mean_yds"] * (3600 / 1760)
    wr_release_vs_forty["release_median_mph"] = wr_release_vs_forty["release_median_yds"] * (3600 / 1760)
    wr_release_vs_forty["forty_peak_mph"] = wr_release_vs_forty["forty_peak_yds"] * (3600 / 1760)

    mo.vstack([
        mo.md(
            f"""
    **WR release speed (pass_forward) vs. 40-yard dash peak speed**

    - WRs with >=1 targeted `pass_forward` play (anchor frame, t_rel_sec == 0): **{len(_wr_targeted_ids)}**
    - WRs with 40-yard dash tracking in `combine_tracking`: **{len(_wr_forty_ids)}**
    - Overlap (both): **{len(_wr_overlap_ids)}** players
    - Targeted WRs missing 40-yd: **{len(_wr_targeted_ids - _wr_forty_ids)}**; 40-yd WRs missing targeted pass_forward: **{len(_wr_forty_ids - _wr_targeted_ids)}**

    **Metrics (speed displayed in mph; stored tracking speed is yd/s):**
    - `forty_peak_mph`: max speed (`s`) across all `FORTY_YARD_DASH` PLAYER frames for the player (combine sprint capacity), converted to mph
    - `release_mean_mph`: mean speed (`s`) at the `pass_forward` anchor frame (`t_rel_sec == 0`) across that player's targeted plays (game-context release moment), converted to mph
    - `n_release_plays`: number of targeted plays contributing to the release mean (varies by player)
    - Color: `team_color` by player's most-frequent `team_abbr` (from `player_play.csv` / `teams_colors_logos.csv`)
    """
        ),
        mo.ui.table(
            wr_release_vs_forty[[
                "display_name", "nfl_position", "team_abbr", "n_release_plays",
                "release_mean_mph", "release_median_mph", "forty_peak_mph",
            ]].round(3).sort_values("release_mean_mph", ascending=False)
        ),
    ])

    return (wr_release_vs_forty,)


@app.cell
def plot_wr_release_vs_forty(alt, mo, wr_release_vs_forty):

    _plot_df = wr_release_vs_forty.dropna(subset=["release_mean_mph", "forty_peak_mph"]).copy()
    _n = len(_plot_df)
    _pearson = _plot_df["forty_peak_mph"].corr(_plot_df["release_mean_mph"])
    _spearman = _plot_df["forty_peak_mph"].rank().corr(_plot_df["release_mean_mph"].rank())

    _color_domain = sorted(_plot_df["team_abbr"].dropna().astype(str).unique().tolist())
    _team_color_map = dict(zip(_plot_df["team_abbr"].astype(str), _plot_df["team_color"].astype(str)))
    _color_range = [_team_color_map.get(_t, "#888888") for _t in _color_domain]

    _tooltip = [
        alt.Tooltip("display_name:N", title="Player"),
        alt.Tooltip("team_abbr:N", title="Team"),
        alt.Tooltip("nfl_position:N", title="Position"),
        alt.Tooltip("n_release_plays:Q", title="Targeted plays (n)"),
        alt.Tooltip("release_mean_mph:Q", title="Mean release speed (mph)", format=".2f"),
        alt.Tooltip("release_median_mph:Q", title="Median release speed (mph)", format=".2f"),
        alt.Tooltip("forty_peak_mph:Q", title="40-yd peak speed (mph)", format=".2f"),
    ]

    _base = alt.Chart(_plot_df).encode(
        x=alt.X("forty_peak_mph:Q", title="40-yard dash peak speed (mph)", scale=alt.Scale(zero=False)),
        y=alt.Y("release_mean_mph:Q", title="Mean speed at pass_forward (mph)", scale=alt.Scale(zero=False)),
    )

    _visible = _base.mark_circle(size=80, opacity=0.8).encode(
        color=alt.Color("team_abbr:N", scale=alt.Scale(domain=_color_domain, range=_color_range), legend=None),
    )
    _hit = _base.mark_circle(size=350, opacity=0.001).encode(tooltip=_tooltip)

    _chart = (_visible + _hit).properties(
        width="container",
        height=420,
        title=alt.TitleParams(
            text="WR mean speed at pass_forward vs. 40-yard dash peak speed",
            subtitle=[
                f"n={_n} WRs with both metrics. Pearson r={_pearson:.2f}, Spearman ρ={_spearman:.2f} (descriptive).",
                "Release speed = mean s at pass_forward anchor (t=0) across targeted plays; 40-yd peak = max s in combine 40-yard dash tracking.",
                "Different constructs: game-context release instant vs. straight-line sprint capacity (see n_release_plays in tooltip). Color = team (most frequent).",
            ],
        ),
    )

    mo.vstack([_chart])

    return


@app.cell
def wr_release_route_dropdown(mo, wr_pass_forward_windows):

    _wr_rel = wr_pass_forward_windows.loc[
        wr_pass_forward_windows["t_rel_sec"] == 0.0,
        ["game_id", "play_id", "nfl_id", "route_ran"],
    ].copy()
    _wr_rel["route_ran"] = _wr_rel["route_ran"].fillna("Unknown")
    _wr_route_counts = (
        _wr_rel.drop_duplicates(["game_id", "play_id", "nfl_id", "route_ran"])
        .groupby("route_ran")
        .size()
        .reset_index(name="n_plays")
        .sort_values(["n_plays", "route_ran"], ascending=[False, True])
    )
    _wr_route_opts = {
        f"{_r.route_ran} (n={int(_r.n_plays)} targeted plays)": _r.route_ran
        for _r in _wr_route_counts.itertuples()
    }

    wr_release_route_dropdown = mo.ui.dropdown(
        options=_wr_route_opts,
        value=next(iter(_wr_route_opts)),
        label="Route type (release speed at pass_forward)",
    )
    # Displayed under the chart.
    None

    return (wr_release_route_dropdown,)


@app.cell
def plot_wr_release_vs_forty_by_route(
    alt,
    combine_tracking,
    mo,
    player_team_colors,
    players,
    wr_pass_forward_windows,
    wr_release_route_dropdown,
):

    _wr_route = wr_release_route_dropdown.value

    # 40-yd peak speed per player (yd/s)
    _forty = combine_tracking.loc[
        (combine_tracking["drill_name"] == "FORTY_YARD_DASH")
        & (combine_tracking["entity_type"] == "PLAYER"),
        ["nfl_id", "s"],
    ]
    _wr_forty_peak = _forty.groupby("nfl_id", as_index=False).agg(forty_peak_yds=("s", "max"))

    # Release speed at pass_forward (t=0) per player for selected route
    _wr_rel = wr_pass_forward_windows.loc[
        wr_pass_forward_windows["t_rel_sec"] == 0.0,
        ["game_id", "play_id", "nfl_id", "s", "route_ran"],
    ].copy()
    _wr_rel["route_ran"] = _wr_rel["route_ran"].fillna("Unknown")
    _wr_rel = _wr_rel.loc[_wr_rel["route_ran"] == _wr_route]

    _wr_release = (
        _wr_rel.groupby("nfl_id", as_index=False)
        .agg(
            release_mean_yds=("s", "mean"),
            release_median_yds=("s", "median"),
            n_release_plays=("s", "size"),
        )
    )

    _plot_df = (
        _wr_release.merge(_wr_forty_peak, on="nfl_id", how="inner")
        .merge(players[["nfl_id", "display_name", "nfl_position"]], on="nfl_id", how="left")
        .merge(player_team_colors[["nfl_id", "team_abbr", "team_color"]], on="nfl_id", how="left")
    )
    _plot_df["team_abbr"] = _plot_df["team_abbr"].fillna("Unknown")
    _plot_df["team_color"] = _plot_df["team_color"].fillna("#888888")
    _plot_df["release_mean_mph"] = _plot_df["release_mean_yds"] * (3600 / 1760)
    _plot_df["release_median_mph"] = _plot_df["release_median_yds"] * (3600 / 1760)
    _plot_df["forty_peak_mph"] = _plot_df["forty_peak_yds"] * (3600 / 1760)

    _n = len(_plot_df)
    _pearson = _plot_df["forty_peak_mph"].corr(_plot_df["release_mean_mph"]) if _n > 2 else float("nan")
    _spearman = _plot_df["forty_peak_mph"].rank().corr(_plot_df["release_mean_mph"].rank()) if _n > 2 else float("nan")

    _color_domain = sorted(_plot_df["team_abbr"].dropna().astype(str).unique().tolist())
    _team_color_map = dict(zip(_plot_df["team_abbr"].astype(str), _plot_df["team_color"].astype(str)))
    _color_range = [_team_color_map.get(_t, "#888888") for _t in _color_domain]

    _tooltip = [
        alt.Tooltip("display_name:N", title="Player"),
        alt.Tooltip("team_abbr:N", title="Team"),
        alt.Tooltip("nfl_position:N", title="Position"),
        alt.Tooltip("n_release_plays:Q", title="Targeted plays on route (n)"),
        alt.Tooltip("release_mean_mph:Q", title="Mean release speed (mph)", format=".2f"),
        alt.Tooltip("release_median_mph:Q", title="Median release speed (mph)", format=".2f"),
        alt.Tooltip("forty_peak_mph:Q", title="40-yd peak speed (mph)", format=".2f"),
    ]

    _base = alt.Chart(_plot_df).encode(
        x=alt.X("forty_peak_mph:Q", title="40-yard dash peak speed (mph)", scale=alt.Scale(zero=False)),
        y=alt.Y("release_mean_mph:Q", title=f"Mean speed at pass_forward (mph) — {_wr_route}", scale=alt.Scale(zero=False)),
    )

    _visible = _base.mark_circle(opacity=0.8).encode(
        size=alt.Size("n_release_plays:Q", title="Targeted plays on route (n)", scale=alt.Scale(range=[30, 400])),
        color=alt.Color("team_abbr:N", scale=alt.Scale(domain=_color_domain, range=_color_range), legend=None),
    )
    _hit = _base.mark_circle(size=350, opacity=0.001).encode(tooltip=_tooltip)

    _chart = (_visible + _hit).properties(
        width="container",
        height=420,
        title=alt.TitleParams(
            text=f"WR mean speed at pass_forward vs. 40-yard dash peak speed — {_wr_route}",
            subtitle=[
                f"n={_n} WRs with both metrics for route {_wr_route}. Pearson r={_pearson:.2f}, Spearman ρ={_spearman:.2f} (descriptive).",
                "Release speed = mean s at pass_forward anchor (t=0) across targeted plays on selected route; dot size = # of such routes ran.",
                "Different constructs: game-context release instant vs. straight-line sprint capacity. Color = team (most frequent).",
            ],
        ),
    )

    mo.vstack([_chart, wr_release_route_dropdown])

    return


@app.cell
def prepare_wr_yprr_vs_forty(
    combine_tracking,
    mo,
    pd,
    player_team_colors,
    players,
    project_root,
):

    # Yards per route run (YPRR) for WRs: total rec_yards / total routes run, regardless of target.
    # route run = player_play row with route_ran not null. rec_yards is NaN on non-target routes -> treat as 0.
    _pp = pd.read_csv(
        project_root / "data" / "player_play.csv",
        usecols=["nfl_id", "route_ran", "rec_yards", "target"],
    )
    _wr_ids = set(players.loc[players["nfl_position"] == "WR", "nfl_id"])
    _wr_routes = _pp.loc[_pp["route_ran"].notna() & _pp["nfl_id"].isin(_wr_ids)].copy()
    _wr_routes["rec_yards_filled"] = _wr_routes["rec_yards"].fillna(0)

    _wr_yprr_route = (
        _wr_routes.groupby(["nfl_id", "route_ran"], as_index=False)
        .agg(
            routes_run=("route_ran", "size"),
            total_rec_yards=("rec_yards_filled", "sum"),
            targets=("target", "sum"),
        )
    )
    _wr_yprr_route["yprr"] = _wr_yprr_route["total_rec_yards"] / _wr_yprr_route["routes_run"]
    _wr_yprr_route["route_scope"] = _wr_yprr_route["route_ran"]

    _wr_yprr_all = (
        _wr_routes.groupby(["nfl_id"], as_index=False)
        .agg(
            routes_run=("route_ran", "size"),
            total_rec_yards=("rec_yards_filled", "sum"),
            targets=("target", "sum"),
        )
    )
    _wr_yprr_all["yprr"] = _wr_yprr_all["total_rec_yards"] / _wr_yprr_all["routes_run"]
    _wr_yprr_all["route_ran"] = "All routes"
    _wr_yprr_all["route_scope"] = "All routes"

    wr_yprr_by_route = pd.concat([_wr_yprr_all, _wr_yprr_route], ignore_index=True)

    # 40-yd peak speed (mph) per WR
    _forty = combine_tracking.loc[
        (combine_tracking["drill_name"] == "FORTY_YARD_DASH")
        & (combine_tracking["entity_type"] == "PLAYER"),
        ["nfl_id", "s"],
    ]
    _wr_forty_peak = _forty.groupby("nfl_id", as_index=False).agg(forty_peak_yds=("s", "max"))
    _wr_forty_peak = _wr_forty_peak.loc[_wr_forty_peak["nfl_id"].isin(_wr_ids)].copy()
    _wr_forty_peak["forty_peak_mph"] = _wr_forty_peak["forty_peak_yds"] * (3600 / 1760)

    wr_yprr_vs_forty = (
        wr_yprr_by_route.merge(_wr_forty_peak[["nfl_id", "forty_peak_mph"]], on="nfl_id", how="inner")
        .merge(players[["nfl_id", "display_name", "nfl_position"]], on="nfl_id", how="left")
        .merge(player_team_colors[["nfl_id", "team_abbr", "team_color"]], on="nfl_id", how="left")
    )
    wr_yprr_vs_forty["team_abbr"] = wr_yprr_vs_forty["team_abbr"].fillna("Unknown")
    wr_yprr_vs_forty["team_color"] = wr_yprr_vs_forty["team_color"].fillna("#888888")

    _wr_yprr_ids = set(wr_yprr_by_route["nfl_id"].unique())
    _wr_forty_ids = set(_wr_forty_peak["nfl_id"].unique())
    _wr_overlap = _wr_yprr_ids & _wr_forty_ids

    _route_counts = (
        _wr_routes.groupby("route_ran")
        .size()
        .sort_values(ascending=False)
    )
    _wr_yprr_route_options = ["All routes"] + _route_counts.index.tolist()

    mo.vstack([
        mo.md(
            f"""
    **WR yards per route run (YPRR) vs. 40-yard dash peak speed (prep)**
    - WRs with >=1 route run (`route_ran` not null, regardless of target): **{len(_wr_yprr_ids)}**
    - WRs with 40-yard dash tracking: **{len(_wr_forty_ids)}**
    - Overlap (both): **{len(_wr_overlap)}**
    - Route runs counted: **{len(_wr_routes):,}** (WRs only); rec_yards missing on non-target routes treated as 0
    - YPRR definition: `total_rec_yards / routes_run` (per player, per selected route / overall)
    """
        ),
    ])

    return wr_yprr_by_route, wr_yprr_vs_forty


@app.cell
def wr_yprr_route_dropdown(mo, wr_yprr_by_route):

    _wr_route_counts = (
        wr_yprr_by_route.loc[wr_yprr_by_route["route_scope"] != "All routes"]
        .groupby("route_scope")["routes_run"]
        .sum()
        .sort_values(ascending=False)
    )
    _wr_yprr_route_options = ["All routes"] + _wr_route_counts.index.tolist()

    wr_yprr_route_dropdown = mo.ui.dropdown(
        options=_wr_yprr_route_options,
        value="All routes",
        label="Route (YPRR vs 40-yd)",
    )
    wr_yprr_route_dropdown

    return (wr_yprr_route_dropdown,)


@app.cell
def plot_wr_yprr_vs_forty(alt, mo, wr_yprr_route_dropdown, wr_yprr_vs_forty):

    _wr_route = wr_yprr_route_dropdown.value
    _plot_df = wr_yprr_vs_forty.loc[wr_yprr_vs_forty["route_scope"] == _wr_route].copy()
    _plot_df = _plot_df.dropna(subset=["forty_peak_mph", "yprr"])

    _n_before = len(_plot_df)
    _avg_routes = _plot_df["routes_run"].mean() if _n_before else 0.0
    _min_routes = 0.2 * _avg_routes
    _plot_df = _plot_df.loc[_plot_df["routes_run"] >= _min_routes].copy()
    _n_dropped = _n_before - len(_plot_df)

    _n = len(_plot_df)
    _pearson = _plot_df["forty_peak_mph"].corr(_plot_df["yprr"]) if _n > 2 else float("nan")
    _spearman = _plot_df["forty_peak_mph"].rank().corr(_plot_df["yprr"].rank()) if _n > 2 else float("nan")

    _color_domain = sorted(_plot_df["team_abbr"].dropna().astype(str).unique().tolist())
    _team_color_map = dict(zip(_plot_df["team_abbr"].astype(str), _plot_df["team_color"].astype(str)))
    _color_range = [_team_color_map.get(_t, "#888888") for _t in _color_domain]

    _tooltip = [
        alt.Tooltip("display_name:N", title="Player"),
        alt.Tooltip("team_abbr:N", title="Team"),
        alt.Tooltip("route_scope:N", title="Route"),
        alt.Tooltip("routes_run:Q", title="Routes run (n)"),
        alt.Tooltip("targets:Q", title="Targets (n)"),
        alt.Tooltip("total_rec_yards:Q", title="Total rec yards", format=".1f"),
        alt.Tooltip("yprr:Q", title="YPRR (yd/route)", format=".3f"),
        alt.Tooltip("forty_peak_mph:Q", title="40-yd peak speed (mph)", format=".2f"),
    ]

    _base = alt.Chart(_plot_df).encode(
        x=alt.X("forty_peak_mph:Q", title="40-yard dash peak speed (mph)", scale=alt.Scale(zero=False)),
        y=alt.Y("yprr:Q", title=f"Yards per route run ({_wr_route})", scale=alt.Scale(zero=False)),
    )

    _visible = _base.mark_circle(opacity=0.8).encode(
        size=alt.Size("routes_run:Q", title="Routes run (n)", scale=alt.Scale(range=[30, 400])),
        color=alt.Color("team_abbr:N", scale=alt.Scale(domain=_color_domain, range=_color_range), legend=None),
    )
    _hit = _base.mark_circle(size=350, opacity=0.001).encode(tooltip=_tooltip)

    _chart = (_visible + _hit).properties(
        width="container",
        height=440,
        title=alt.TitleParams(
            text=f"WR 40-yard peak speed vs. yards per route run — {_wr_route}",
            subtitle=[
                f"Min routes filter: routes_run >= {_min_routes:.1f} (20% of mean {_avg_routes:.1f}) — removed {_n_dropped} of {_n_before} WRs; n={_n} shown.",
                f"Pearson r={_pearson:.2f}, Spearman ρ={_spearman:.2f} on filtered n (descriptive; observational).",
                "YPRR = total rec_yards / routes_run for selected route (routes counted regardless of target; rec_yards NaN treated as 0).",
                "Dot size = routes run. 40-yd peak = max combine 40-yard tracking speed (mph). Color = team (most frequent). Hover for details.",
            ],
        ),
    )

    mo.vstack([_chart, wr_yprr_route_dropdown])

    return


@app.cell
def plot_route_yprr_vs_mean40_forty(
    alt,
    mo,
    wr_yprr_by_route,
    wr_yprr_vs_forty,
):

    # One point per route_ran (aggregate across WRs, NOT per WR x route).
    # y = route YPRR = sum(rec_yards) / sum(routes_run) over qualifying WR-route rows (same WR cohort as x).
    # x = mean 40-yd peak speed (mph) across qualifying WRs on that route (each WR counted once).

    _wr_route_base = wr_yprr_vs_forty.loc[
        wr_yprr_vs_forty["route_scope"] != "All routes"
    ].dropna(subset=["forty_peak_mph", "yprr"]).copy()

    # Per-route 20% min-routes filter on player-route rows (same WRs feed both x and y)
    _wr_route_base["route_mean_wr_routes"] = _wr_route_base.groupby("route_scope")["routes_run"].transform("mean")
    _wr_route_base = _wr_route_base.loc[_wr_route_base["routes_run"] >= 0.2 * _wr_route_base["route_mean_wr_routes"]].copy()

    # Unfiltered totals across ALL WR route runs on each route (for size, reference YPRR, volume context)
    _all_tot = (
        wr_yprr_by_route.loc[wr_yprr_by_route["route_scope"] != "All routes"]
        .groupby("route_scope", as_index=False)
        .agg(
            all_routes_run=("routes_run", "sum"),
            all_rec_yards=("total_rec_yards", "sum"),
        )
    )
    _all_tot["pooled_yprr_all_runs"] = _all_tot["all_rec_yards"] / _all_tot["all_routes_run"]

    _route_pts = (
        _wr_route_base.groupby("route_scope", as_index=False)
        .agg(
            yprr_yards=("total_rec_yards", "sum"),
            yprr_routes=("routes_run", "sum"),
            n_wrs=("nfl_id", "nunique"),
            mean40_mph=("forty_peak_mph", "mean"),
            median40_mph=("forty_peak_mph", "median"),
            sd40_mph=("forty_peak_mph", "std"),
        )
    )
    _route_pts["yprr"] = _route_pts["yprr_yards"] / _route_pts["yprr_routes"]
    _route_pts = _route_pts.merge(
        _all_tot[["route_scope", "all_routes_run", "pooled_yprr_all_runs"]],
        left_on="route_scope",
        right_on="route_scope",
        how="left",
    ).rename(columns={"route_scope": "route_ran"}).drop(columns=["route_scope"], errors="ignore")

    # Correlations (descriptive; on the 12 route-level means)
    _r_all = _route_pts["mean40_mph"].corr(_route_pts["yprr"])
    _rho_all = _route_pts["mean40_mph"].rank().corr(_route_pts["yprr"].rank())

    _hi_vol = _route_pts.loc[_route_pts["all_routes_run"] >= 1000]
    _r_hi = _hi_vol["mean40_mph"].corr(_hi_vol["yprr"]) if len(_hi_vol) > 2 else float("nan")
    _rho_hi = _hi_vol["mean40_mph"].rank().corr(_hi_vol["yprr"].rank()) if len(_hi_vol) > 2 else float("nan")

    _x_min = float(_route_pts["mean40_mph"].min())
    _x_max = float(_route_pts["mean40_mph"].max())
    _x_span = max(_x_max - _x_min, 1e-6)
    _y_min = float(_route_pts["yprr"].min())
    _y_max = float(_route_pts["yprr"].max())
    _y_span = max(_y_max - _y_min, 1e-6)

    _tooltip = [
        alt.Tooltip("route_ran:N", title="Route"),
        alt.Tooltip("mean40_mph:Q", title="Mean 40 peak (mph, per WR)", format=".3f"),
        alt.Tooltip("median40_mph:Q", title="Median 40 peak (mph)", format=".3f"),
        alt.Tooltip("sd40_mph:Q", title="SD of 40 peak (mph)", format=".3f"),
        alt.Tooltip("yprr:Q", title="Route YPRR (same WR cohort)", format=".3f"),
        alt.Tooltip("pooled_yprr_all_runs:Q", title="Route YPRR (all WR runs)", format=".3f"),
        alt.Tooltip("yprr_yards:Q", title="Rec yards (qualifying WRs)", format=".0f"),
        alt.Tooltip("yprr_routes:Q", title="Routes run (qualifying WRs)", format=".0f"),
        alt.Tooltip("all_routes_run:Q", title="Total routes run (all WRs)", format=".0f"),
        alt.Tooltip("n_wrs:Q", title="Qualifying WRs (n)"),
    ]

    _base = alt.Chart(_route_pts).encode(
        x=alt.X(
            "mean40_mph:Q",
            title="Mean 40-yard dash peak speed of WRs on route (mph)",
            scale=alt.Scale(domain=[_x_min - 0.12 * _x_span, _x_max + 0.12 * _x_span], nice=False),
        ),
        y=alt.Y(
            "yprr:Q",
            title="Route YPRR (total rec yards / routes run, yd/route)",
            scale=alt.Scale(domain=[max(0.0, _y_min - 0.15 * _y_span), _y_max + 0.2 * _y_span], nice=True),
        ),
    )

    _points = _base.mark_circle(opacity=0.85).encode(
        size=alt.Size("all_routes_run:Q", title="Total route runs (all WRs)", scale=alt.Scale(range=[120, 900])),
        color=alt.Color("route_ran:N", legend=None),
    )
    _labels = _base.mark_text(dy=-14, fontSize=11, fontWeight="bold", color="#222222").encode(
        text="route_ran:N",
    )
    # Invisible hit target on top so hover works anywhere near a dot/label
    _hit = _base.mark_circle(size=380, opacity=0.001).encode(tooltip=_tooltip)

    _chart = (_points + _labels + _hit).properties(
        width="container",
        height=480,
        title=alt.TitleParams(
            text="One point per route: route YPRR vs. mean 40-yard dash peak speed",
            subtitle=[
                f"Mean 40 speed spans only {_x_min:.3f}–{_x_max:.3f} mph (width {_x_span:.3f} mph) — x-axis zoomed to data; visual spread is exaggerated.",
                f"All {len(_route_pts)} routes: Pearson r={_r_all:.2f}, Spearman ρ={_rho_all:.2f}. Routes with ≥1,000 total runs (n={len(_hi_vol)}): r={_r_hi:.2f}, ρ={_rho_hi:.2f}.",
                "Each dot = one route across qualifying WRs (WRs passing 20% of route's mean routes_run & with 40 data; each WR counted once in mean 40).",
                "Size = total route runs (all WRs). Dot labels = route name. Ecological/route-level means; small-volume routes can swing r (descriptive, not causal).",
            ],
        ),
    )

    mo.vstack([
        _chart,
        mo.ui.table(
            _route_pts[[
                "route_ran", "n_wrs", "all_routes_run", "yprr_routes", "yprr_yards",
                "yprr", "pooled_yprr_all_runs", "mean40_mph", "median40_mph", "sd40_mph",
            ]].sort_values("yprr", ascending=False).round(3).reset_index(drop=True),
            selection=None,
        ),
    ])

    return


@app.cell
def prepare_wr_te_yprr_vs_forty(
    combine_tracking,
    mo,
    pd,
    players,
    project_root,
):

    # Offensive skill cohort ONLY: WR and TE (RB excluded).
    # Route filter: route_ran not null AND (pass_result in {"C", "I"} OR (pass_result == "IN" AND target == True)).
    _pp = pd.read_csv(
        project_root / "data" / "player_play.csv",
        usecols=["nfl_id", "route_ran", "rec_yards", "target", "pass_result"],
    )
    _wr_te_players = players.loc[players["nfl_position"].isin(["WR", "TE"]), ["nfl_id", "nfl_position"]]
    _s = _pp.merge(_wr_te_players, on="nfl_id", how="inner")
    _s = _s.loc[_s["route_ran"].notna()].copy()
    _s["y0"] = _s["rec_yards"].fillna(0)
    _s["is_ci"] = _s["pass_result"].isin(["C", "I"])
    _s["is_targeted_in"] = (_s["pass_result"] == "IN") & (_s["target"] == True)
    _s["qual_route"] = _s["is_ci"] | _s["is_targeted_in"]

    # 40-yard dash peak speed (mph) per player
    _forty = combine_tracking.loc[
        (combine_tracking["drill_name"] == "FORTY_YARD_DASH")
        & (combine_tracking["entity_type"] == "PLAYER"),
        ["nfl_id", "s"],
    ]
    _wr_te_forty = _forty.groupby("nfl_id", as_index=False).agg(forty_peak_yds=("s", "max"))
    _wr_te_forty["forty_peak_mph"] = _wr_te_forty["forty_peak_yds"] * (3600 / 1760)

    _q = (
        _s.loc[_s["qual_route"]]
        .groupby("nfl_id", as_index=False)
        .agg(
            routes_run=("route_ran", "size"),
            total_rec_yards=("y0", "sum"),
            targets=("target", "sum"),
            n_ci_routes=("is_ci", "sum"),
            n_tin_routes=("is_targeted_in", "sum"),
        )
    )
    _all_r = (
        _s.groupby("nfl_id", as_index=False)
        .agg(all_routes_run=("route_ran", "size"), all_rec_yards=("y0", "sum"))
    )
    _wr_te_pos_map = _wr_te_players.set_index("nfl_id")["nfl_position"]

    wr_te_yprr_players = (
        _q.merge(_all_r, on="nfl_id", how="left")
        .merge(_wr_te_forty[["nfl_id", "forty_peak_mph"]], on="nfl_id", how="left")
    )
    wr_te_yprr_players["nfl_position"] = wr_te_yprr_players["nfl_id"].map(_wr_te_pos_map)

    # Per-player-per-route qualifying routes/yards/targets (grain for route-separated charts)
    wr_te_route_player_rows = (
        _s.loc[_s["qual_route"]]
        .groupby(["nfl_id", "nfl_position", "route_ran"], as_index=False)
        .agg(
            routes_run=("route_ran", "size"),
            total_rec_yards=("y0", "sum"),
            targets=("target", "sum"),
        )
        .merge(_wr_te_forty[["nfl_id", "forty_peak_mph"]], on="nfl_id", how="inner")
    )

    # Reference: per (route, position) totals across ALL qualifying routes at that position (no 40/20% filter)
    wr_te_route_pos_ref = (
        _s.loc[_s["qual_route"]]
        .groupby(["route_ran", "nfl_position"], as_index=False)
        .agg(route_all_routes=("route_ran", "size"), route_all_yards=("y0", "sum"))
    )
    wr_te_route_pos_ref["route_all_yprr"] = (
        wr_te_route_pos_ref["route_all_yards"] / wr_te_route_pos_ref["route_all_routes"]
    )


    def build_wr_te_route_position_points(min_routes_frac=0.0):
        """Aggregate qualifying route stats per (route_ran, nfl_position).

        If min_routes_frac > 0: first select the position-level pool of players (with 40 data) whose
        overall qualifying routes_run >= min_routes_frac * mean(routes_run at that position),
        then aggregate per route over the routes run by that selected player pool.
        Returns (agg_df, cutoff_summary_dict).
        """
        _pool = wr_te_yprr_players.dropna(subset=["forty_peak_mph"]).copy()
        _pool = _pool.loc[_pool["routes_run"] > 0].copy()
        _cuts = {}

        if min_routes_frac and min_routes_frac > 0:
            _pool["mean_routes_pos"] = _pool.groupby("nfl_position")["routes_run"].transform("mean")
            _pool["cutoff"] = min_routes_frac * _pool["mean_routes_pos"]
            _cuts = {}
            for _pos, _g in _pool.groupby("nfl_position"):
                _kept = _g.loc[_g["routes_run"] >= _g["cutoff"], "nfl_id"]
                _cuts[_pos] = {
                    "cutoff": float(_g["cutoff"].iloc[0]),
                    "n_before": int(len(_g)),
                    "n_kept": int(len(_kept)),
                    "n_removed": int(len(_g) - len(_kept)),
                    "kept_ids": set(_kept),
                }
            _keep_ids = set().union(*[_v["kept_ids"] for _v in _cuts.values()])
            _src = wr_te_route_player_rows.loc[wr_te_route_player_rows["nfl_id"].isin(_keep_ids)].copy()
        else:
            _src = wr_te_route_player_rows.copy()

        _agg = (
            _src.groupby(["route_ran", "nfl_position"], as_index=False)
            .agg(
                n_players=("nfl_id", "nunique"),
                sum_yards=("total_rec_yards", "sum"),
                sum_routes=("routes_run", "sum"),
                sum_targets=("targets", "sum"),
                mean40_mph=("forty_peak_mph", "mean"),
                median40_mph=("forty_peak_mph", "median"),
                sd40_mph=("forty_peak_mph", "std"),
            )
        )
        _agg["yprr"] = _agg["sum_yards"] / _agg["sum_routes"]
        _agg = _agg.merge(wr_te_route_pos_ref[["route_ran", "nfl_position", "route_all_routes", "route_all_yprr"]],
                          on=["route_ran", "nfl_position"], how="left")
        _agg["sd40_mph"] = _agg["sd40_mph"].fillna(0.0)
        _agg["sd_lo_mph"] = _agg["mean40_mph"] - _agg["sd40_mph"]
        _agg["sd_hi_mph"] = _agg["mean40_mph"] + _agg["sd40_mph"]
        _agg["pos_label"] = _agg["nfl_position"] + " (" + _agg["n_players"].astype(str) + ")"
        return _agg, _cuts


    # Route disposition summary for markdown
    _disp = (
        _s.groupby(["nfl_position", "pass_result"]).size().unstack(fill_value=0).reindex(["WR", "TE"], fill_value=0)
    )
    _tin_n = _s.loc[_s["is_targeted_in"]].groupby("nfl_position").size().reindex(["WR", "TE"], fill_value=0)
    _disp["IN_targeted_kept"] = _tin_n
    _disp["IN_nontargeted_removed"] = _disp.get("IN", 0) - _tin_n
    wr_te_pass_result_route_counts = _disp.reset_index()

    _n_wr_all = (_s.loc[_s["qual_route"] & (_s["nfl_position"] == "WR"), "nfl_id"].nunique())
    _n_te_all = (_s.loc[_s["qual_route"] & (_s["nfl_position"] == "TE"), "nfl_id"].nunique())

    mo.md(
        f"""
    **Skill-position YPRR prep (WR & TE only; RB excluded) — route-separated**

    - **Routes included:** `route_ran` not null AND (`pass_result` in `C`/`I` OR (`pass_result == "IN"` AND `target == True`)).
      - Includes untargeted `C`/`I` routes plus targeted interception (`IN`) routes; excludes sacks (`S`), scrambles/runs (`R`), and non-targeted interceptions.
    - Per-route stats are computed from `wr_te_route_player_rows` (WR/TE × route) so each panel can separate by `route_ran`.
    - Players with >=1 qualifying route: WR = **{_n_wr_all}**, TE = **{_n_te_all}** (40-yd peak in mph on each player).
    """
    )

    return (
        build_wr_te_route_position_points,
        wr_te_route_player_rows,
        wr_te_route_pos_ref,
        wr_te_yprr_players,
    )


@app.cell
def plot_wr_te_yprr_vs_forty_unfiltered(
    alt,
    build_wr_te_route_position_points,
    mo,
    wr_te_route_player_rows,
):

    _agg, _ = build_wr_te_route_position_points(0.0)

    _route_order = (
        wr_te_route_player_rows.groupby("route_ran")["routes_run"].sum().sort_values(ascending=False).index.tolist()
    )

    _color_scale = alt.Scale(domain=["WR", "TE"], range=["#4C78A8", "#F58518"])
    _pos_color = alt.Color("nfl_position:N", title="Position", scale=_color_scale)
    _x_offset_scale = alt.Scale(domain=["WR", "TE"])

    _x_enc = alt.X("route_ran:N", title="Route type", sort=_route_order)

    _tooltip_common = [
        alt.Tooltip("route_ran:N", title="Route"),
        alt.Tooltip("nfl_position:N", title="Position"),
        alt.Tooltip("n_players:Q", title="Players on this route (n)"),
        alt.Tooltip("sum_routes:Q", title="Qualifying routes on route", format=".0f"),
        alt.Tooltip("sum_yards:Q", title="Rec yards on route", format=".0f"),
        alt.Tooltip("sum_targets:Q", title="Targets on route", format=".0f"),
        alt.Tooltip("yprr:Q", title="YPRR on route (plotted players)", format=".3f"),
        alt.Tooltip("route_all_yprr:Q", title="YPRR on route (all players at pos)", format=".3f"),
        alt.Tooltip("mean40_mph:Q", title="Mean 40 peak (mph)", format=".3f"),
        alt.Tooltip("sd40_mph:Q", title="SD of 40 peak (mph)", format=".3f"),
        alt.Tooltip("median40_mph:Q", title="Median 40 peak (mph)", format=".3f"),
    ]

    _y_max_top = float(_agg["yprr"].max()) * 1.15

    _yprr_bars = alt.Chart(_agg).mark_bar(opacity=0.9).encode(
        x=_x_enc,
        y=alt.Y("yprr:Q", title="YPRR (yd/route)", scale=alt.Scale(domain=[0, _y_max_top], nice=True)),
        xOffset=alt.XOffset("nfl_position:N", scale=_x_offset_scale),
        color=_pos_color,
        tooltip=_tooltip_common,
    )

    _top = _yprr_bars.properties(
        width=860,
        height=250,
        title=alt.TitleParams(text="YPRR by route — WR vs TE (C/I + targeted INT routes, NO 20% filter)", fontSize=13, anchor="start"),
    ).configure_title(fontSize=13, anchor="start")

    _y40_min = float(_agg["sd_lo_mph"].min())
    _y40_max = float(_agg["sd_hi_mph"].max())
    _y40_pad = max((_y40_max - _y40_min) * 0.12, 0.15)
    _y40_scale = alt.Scale(domain=[_y40_min - _y40_pad, _y40_max + _y40_pad], zero=False, nice=False)

    _sd_err = alt.Chart(_agg).mark_rule(strokeWidth=2, opacity=0.65).encode(
        x=_x_enc,
        xOffset=alt.XOffset("nfl_position:N", scale=_x_offset_scale),
        y=alt.Y("sd_lo_mph:Q", title="Mean 40 peak (mph)", scale=_y40_scale),
        y2="sd_hi_mph:Q",
        color=_pos_color,
        tooltip=_tooltip_common,
    )
    _pts40 = alt.Chart(_agg).mark_circle(size=90).encode(
        x=_x_enc,
        xOffset=alt.XOffset("nfl_position:N", scale=_x_offset_scale),
        y=alt.Y("mean40_mph:Q", title="Mean 40 peak (mph)", scale=_y40_scale),
        color=_pos_color,
    )
    _hit40 = alt.Chart(_agg).mark_circle(size=300, opacity=0.001).encode(
        x=_x_enc,
        xOffset=alt.XOffset("nfl_position:N", scale=_x_offset_scale),
        y=alt.Y("mean40_mph:Q", title="Mean 40 peak (mph)", scale=_y40_scale),
        tooltip=_tooltip_common,
    )

    _bot = (_sd_err + _pts40 + _hit40).properties(
        width=860,
        height=240,
        title=alt.TitleParams(text="Mean 40-yd peak speed by route — same route order & players (error bars = ±1 SD; y-axis zoomed, non-zero)", fontSize=13, anchor="start"),
    ).configure_title(fontSize=13, anchor="start")

    mo.vstack([
        mo.md(
            "**Route type on the x-axis; position shown by color (WR blue, TE orange).** "
            "Positions = WR and TE only (RB excluded). Qualifying routes = `route_ran` not null AND (`pass_result` C/I OR targeted `IN`); "
            "excludes sacks, scrambles, and untargeted INTs. Same players feed each YPRR bar and 40-speed point at that route. "
            "Routes ordered by qualifying route volume. No correlation computed across routes/positions (descriptive, observational)."
        ),
        _top,
        _bot,
        mo.ui.table(
            _agg[[
                "route_ran", "nfl_position", "n_players", "sum_routes", "sum_yards", "sum_targets",
                "yprr", "route_all_yprr", "mean40_mph", "median40_mph", "sd40_mph",
            ]].sort_values(["route_ran", "nfl_position"]).round(3).reset_index(drop=True),
            selection=None,
        ),
    ])

    return


@app.cell
def plot_wr_te_yprr_vs_forty_min_routes_20(
    alt,
    build_wr_te_route_position_points,
    mo,
    wr_te_route_player_rows,
):

    _agg, _cuts = build_wr_te_route_position_points(0.2)

    _route_order = (
        wr_te_route_player_rows.groupby("route_ran")["routes_run"].sum().sort_values(ascending=False).index.tolist()
    )

    _color_scale = alt.Scale(domain=["WR", "TE"], range=["#4C78A8", "#F58518"])
    _pos_color = alt.Color("nfl_position:N", title="Position", scale=_color_scale)
    _x_offset_scale = alt.Scale(domain=["WR", "TE"])

    _x_enc = alt.X("route_ran:N", title="Route type", sort=_route_order)

    _cut_str = "; ".join(
        f"{_pos}: cutoff >= {_c['cutoff']:.1f} qualifying routes ({_c['n_kept']} kept, {_c['n_removed']} removed)"
        for _pos, _c in sorted(_cuts.items())
    )

    _tooltip_common = [
        alt.Tooltip("route_ran:N", title="Route"),
        alt.Tooltip("nfl_position:N", title="Position"),
        alt.Tooltip("n_players:Q", title="Kept players who ran this route (n)"),
        alt.Tooltip("sum_routes:Q", title="Qualifying routes on route", format=".0f"),
        alt.Tooltip("sum_yards:Q", title="Rec yards on route", format=".0f"),
        alt.Tooltip("sum_targets:Q", title="Targets on route", format=".0f"),
        alt.Tooltip("yprr:Q", title="YPRR on route (plotted players)", format=".3f"),
        alt.Tooltip("route_all_yprr:Q", title="YPRR on route (all players at pos, unfiltered)", format=".3f"),
        alt.Tooltip("mean40_mph:Q", title="Mean 40 peak (mph)", format=".3f"),
        alt.Tooltip("sd40_mph:Q", title="SD of 40 peak (mph)", format=".3f"),
        alt.Tooltip("median40_mph:Q", title="Median 40 peak (mph)", format=".3f"),
    ]

    _y_max_top = float(_agg["yprr"].max()) * 1.15

    _yprr_bars = alt.Chart(_agg).mark_bar(opacity=0.9).encode(
        x=_x_enc,
        y=alt.Y("yprr:Q", title="YPRR (yd/route)", scale=alt.Scale(domain=[0, _y_max_top], nice=True)),
        xOffset=alt.XOffset("nfl_position:N", scale=_x_offset_scale),
        color=_pos_color,
        tooltip=_tooltip_common,
    )

    _top = _yprr_bars.properties(
        width=860,
        height=250,
        title=alt.TitleParams(text="YPRR by route — WR vs TE (C/I + targeted INT routes, WITH position-level 20% filter)", fontSize=13, anchor="start"),
    ).configure_title(fontSize=13, anchor="start")

    _y40_min = float(_agg["sd_lo_mph"].min())
    _y40_max = float(_agg["sd_hi_mph"].max())
    _y40_pad = max((_y40_max - _y40_min) * 0.12, 0.15)
    _y40_scale = alt.Scale(domain=[_y40_min - _y40_pad, _y40_max + _y40_pad], zero=False, nice=False)

    _sd_err = alt.Chart(_agg).mark_rule(strokeWidth=2, opacity=0.65).encode(
        x=_x_enc,
        xOffset=alt.XOffset("nfl_position:N", scale=_x_offset_scale),
        y=alt.Y("sd_lo_mph:Q", title="Mean 40 peak (mph)", scale=_y40_scale),
        y2="sd_hi_mph:Q",
        color=_pos_color,
        tooltip=_tooltip_common,
    )
    _pts40 = alt.Chart(_agg).mark_circle(size=90).encode(
        x=_x_enc,
        xOffset=alt.XOffset("nfl_position:N", scale=_x_offset_scale),
        y=alt.Y("mean40_mph:Q", title="Mean 40 peak (mph)", scale=_y40_scale),
        color=_pos_color,
    )
    _hit40 = alt.Chart(_agg).mark_circle(size=300, opacity=0.001).encode(
        x=_x_enc,
        xOffset=alt.XOffset("nfl_position:N", scale=_x_offset_scale),
        y=alt.Y("mean40_mph:Q", title="Mean 40 peak (mph)", scale=_y40_scale),
        tooltip=_tooltip_common,
    )

    _bot = (_sd_err + _pts40 + _hit40).properties(
        width=860,
        height=240,
        title=alt.TitleParams(text="Mean 40-yd peak speed by route — same route order & kept players (error bars = ±1 SD; y-axis zoomed, non-zero)", fontSize=13, anchor="start"),
    ).configure_title(fontSize=13, anchor="start")

    mo.vstack([
        mo.md(
            f"**Route type on the x-axis; position shown by color (WR blue, TE orange).** Position-level 20% min-routes pool (unchanged from prior chart): {_cut_str}. "
            "Each route shows routes run by those kept players. Qualifying routes = `route_ran` not null AND (`pass_result` C/I OR targeted `IN`); "
            "excludes sacks, scrambles, and untargeted INTs. Routes ordered by overall qualifying route volume. Observational."
        ),
        _top,
        _bot,
        mo.ui.table(
            _agg[[
                "route_ran", "nfl_position", "n_players", "sum_routes", "sum_yards", "sum_targets",
                "yprr", "route_all_yprr", "mean40_mph", "median40_mph", "sd40_mph",
            ]].sort_values(["route_ran", "nfl_position"]).round(3).reset_index(drop=True),
            selection=None,
        ),
    ])

    return


@app.cell
def prepare_wr_te_route_scatter(
    alt,
    mo,
    wr_te_route_player_rows,
    wr_te_route_pos_ref,
    wr_te_yprr_players,
):

    # Pooled WR+TE route-level scatter data (12 route dots; position is NOT a series/axis).
    # Reuses wr_te_route_player_rows from VZia:
    #   - one row per (nfl_id, nfl_position, route_ran) for players WITH tracking 40 peak speed
    #   - qualifying routes only: route_ran not null AND (pass_result in C/I OR (IN AND target=True))
    # Cohort is WR and TE only (RB excluded).

    _ROUTE_LABEL_OFFSETS = {'ANGLE': (0, -20), 'FLAT': (-40, -24), 'IN': (0, 30), 'CORNER': (40, -24), 'GO': (-46, -10), 'HITCH': (0, -20), 'OUT': (-40, -24), 'SLANT': (-40, -24), 'POST': (40, -24), 'CROSS': (0, -20), 'WHEEL': (0, -20), 'SCREEN': (0, -20)}

    _wr_ref = (
        wr_te_route_pos_ref.groupby("route_ran", as_index=False)
        .agg(_ref_yards=("route_all_yards", "sum"), _ref_routes=("route_all_routes", "sum"))
    )
    _wr_ref["route_all_yprr"] = _wr_ref["_ref_yards"] / _wr_ref["_ref_routes"]
    _wr_ref = _wr_ref[["route_ran", "route_all_yprr", "_ref_routes"]].rename(
        columns={"_ref_routes": "route_all_routes"}
    )


    def _agg_pooled_route_points(_sub):
        _g = (
            _sub.groupby("route_ran", as_index=False)
            .agg(
                n_players=("nfl_id", "nunique"),
                sum_routes=("routes_run", "sum"),
                sum_yards=("total_rec_yards", "sum"),
                sum_targets=("targets", "sum"),
                mean40_mph=("forty_peak_mph", "mean"),
                median40_mph=("forty_peak_mph", "median"),
                sd40_mph=("forty_peak_mph", "std"),
            )
        )
        _g["yprr"] = _g["sum_yards"] / _g["sum_routes"]
        _g["sd40_mph"] = _g["sd40_mph"].fillna(0.0)
        _g["sd_lo_mph"] = _g["mean40_mph"] - _g["sd40_mph"]
        _g["sd_hi_mph"] = _g["mean40_mph"] + _g["sd40_mph"]
        return _g.merge(_wr_ref, on="route_ran", how="left")


    wr_te_route_scatter_unfiltered = _agg_pooled_route_points(wr_te_route_player_rows)

    # Position-level 20% pool (identical player selection to prior 20% chart: based on overall qualifying routes per player among WR/TE with tracking 40)
    _pool = wr_te_yprr_players.dropna(subset=["forty_peak_mph"]).copy()
    _pool = _pool.loc[_pool["routes_run"] > 0].copy()
    _pool["mean_routes_pos"] = _pool.groupby("nfl_position")["routes_run"].transform("mean")
    _pool["cutoff"] = 0.2 * _pool["mean_routes_pos"]

    _cut_info = {}
    _keep_ids = set()
    for _pos, _g in _pool.groupby("nfl_position"):
        _kept = _g.loc[_g["routes_run"] >= _g["cutoff"], "nfl_id"]
        _keep_ids.update(_kept)
        _cut_info[_pos] = {
            "cutoff": float(_g["cutoff"].iloc[0]),
            "n_before": int(len(_g)),
            "n_kept": int(len(_kept)),
            "n_removed": int(len(_g) - len(_kept)),
        }

    wr_te_route_scatter_cut_str = "; ".join(
        f"{_pos}: >= {_c['cutoff']:.1f} qualifying routes ({_c['n_kept']} kept, {_c['n_removed']} removed)"
        for _pos, _c in sorted(_cut_info.items())
    )

    wr_te_route_scatter_min_routes_20 = _agg_pooled_route_points(
        wr_te_route_player_rows.loc[wr_te_route_player_rows["nfl_id"].isin(_keep_ids)]
    )

    # Canonical route order and route color palette (consistent across both charts)
    wr_te_route_order = (
        wr_te_route_scatter_unfiltered.sort_values("sum_routes", ascending=False)["route_ran"].tolist()
    )
    wr_te_route_scatter_unfiltered = wr_te_route_scatter_unfiltered.set_index("route_ran").loc[wr_te_route_order].reset_index()
    wr_te_route_scatter_min_routes_20 = wr_te_route_scatter_min_routes_20.set_index("route_ran").loc[wr_te_route_order].reset_index()

    # Shared non-zero x and y domains across BOTH charts so they can be compared directly
    _xmin = min(float(wr_te_route_scatter_unfiltered["sd_lo_mph"].min()), float(wr_te_route_scatter_min_routes_20["sd_lo_mph"].min()))
    _xmax = max(float(wr_te_route_scatter_unfiltered["sd_hi_mph"].max()), float(wr_te_route_scatter_min_routes_20["sd_hi_mph"].max()))
    _xpad = max((_xmax - _xmin) * 0.06, 0.12)
    _ymin = min(float(wr_te_route_scatter_unfiltered["yprr"].min()), float(wr_te_route_scatter_min_routes_20["yprr"].min()))
    _ymax = max(float(wr_te_route_scatter_unfiltered["yprr"].max()), float(wr_te_route_scatter_min_routes_20["yprr"].max()))
    _yspan = _ymax - _ymin
    wr_te_route_scatter_domains = {
        "x": [_xmin - _xpad, _xmax + _xpad],
        "y": [max(0.0, _ymin - 0.16 * _yspan), _ymax + 0.15 * _yspan],
    }

    # Pre-verified non-overlapping label pixel offsets converted to data coordinates (inner plot = 880 x 500 px)
    _W, _H = 880.0, 500.0
    _xd, _yd = wr_te_route_scatter_domains["x"], wr_te_route_scatter_domains["y"]

    for _df in (wr_te_route_scatter_unfiltered, wr_te_route_scatter_min_routes_20):
        _df["dx_px"] = _df["route_ran"].map(lambda r: _ROUTE_LABEL_OFFSETS[r][0])
        _df["dy_px"] = _df["route_ran"].map(lambda r: _ROUTE_LABEL_OFFSETS[r][1])
        _df["label_x_mph"] = _df["mean40_mph"] + (_df["dx_px"] / _W) * (_xd[1] - _xd[0])
        _df["label_y_yprr"] = _df["yprr"] - (_df["dy_px"] / _H) * (_yd[1] - _yd[0])
        # Leader line endpoints stop at 62% of the way to label center so lines never cross text
        _df["lead_x_mph"] = _df["mean40_mph"] + 0.62 * (_df["label_x_mph"] - _df["mean40_mph"])
        _df["lead_y_yprr"] = _df["yprr"] + 0.62 * (_df["label_y_yprr"] - _df["yprr"])


    def build_wr_te_route_scatter_chart(df, title_text, subtitle_lines):
        """12-dot route scatter: x = mean tracking 40 peak speed (mph), y = YPRR (WR+TE pooled)."""
        _route_colors = [
            "#4E79A7", "#F28E2B", "#E15759", "#76B7B2", "#59A14F", "#D49C00",
            "#B07AA1", "#D65F8C", "#9C755F", "#7F7F7F", "#2B6CB0", "#6B46C1",
        ]
        _color_scale = alt.Scale(domain=wr_te_route_order, range=_route_colors)
        _x_scale = alt.Scale(domain=wr_te_route_scatter_domains["x"], nice=False)
        _y_scale = alt.Scale(domain=wr_te_route_scatter_domains["y"], nice=False)
        _x_title = "Mean 40-yard dash peak speed on route (mph)"
        _y_title = "YPRR on route (yd/route)"

        _color = alt.Color("route_ran:N", scale=_color_scale, legend=None)

        _tooltip = [
            alt.Tooltip("route_ran:N", title="Route"),
            alt.Tooltip("n_players:Q", title="Players on route with 40 (n)"),
            alt.Tooltip("sum_routes:Q", title="Qualifying routes on route", format=".0f"),
            alt.Tooltip("sum_yards:Q", title="Rec yards on route", format=".0f"),
            alt.Tooltip("sum_targets:Q", title="Targets on route", format=".0f"),
            alt.Tooltip("yprr:Q", title="YPRR on route (these players)", format=".3f"),
            alt.Tooltip("route_all_yprr:Q", title="YPRR (all WR/TE at route, incl. no 40)", format=".3f"),
            alt.Tooltip("mean40_mph:Q", title="Mean 40 peak (mph)", format=".3f"),
            alt.Tooltip("median40_mph:Q", title="Median 40 peak (mph)", format=".3f"),
            alt.Tooltip("sd40_mph:Q", title="SD of 40 peak (mph)", format=".3f"),
        ]

        _bars = alt.Chart(df).mark_rule(strokeWidth=3, opacity=0.4).encode(
            x=alt.X("sd_lo_mph:Q", title=_x_title, scale=_x_scale, axis=alt.Axis(format=".2f")),
            x2="sd_hi_mph:Q",
            y=alt.Y("yprr:Q", title=_y_title, scale=_y_scale),
            color=_color,
        )

        _lead_df = df.loc[(df["dx_px"] ** 2 + df["dy_px"] ** 2) > 24 ** 2]
        _leads = alt.Chart(_lead_df).mark_rule(strokeWidth=1, opacity=0.35, color="#555555").encode(
            x=alt.X("mean40_mph:Q", title=_x_title, scale=_x_scale, axis=alt.Axis(format=".2f")),
            x2="lead_x_mph:Q",
            y=alt.Y("yprr:Q", title=_y_title, scale=_y_scale),
            y2="lead_y_yprr:Q",
        )

        _pts = alt.Chart(df).mark_circle(size=170, opacity=0.92).encode(
            x=alt.X("mean40_mph:Q", title=_x_title, scale=_x_scale, axis=alt.Axis(format=".2f")),
            y=alt.Y("yprr:Q", title=_y_title, scale=_y_scale),
            color=_color,
        )

        _labels = alt.Chart(df).mark_text(
            fontSize=11, fontWeight="bold", color="#1F2937", align="center", baseline="middle"
        ).encode(
            x=alt.X("label_x_mph:Q", title=_x_title, scale=_x_scale, axis=alt.Axis(format=".2f")),
            y=alt.Y("label_y_yprr:Q", title=_y_title, scale=_y_scale),
            text="route_ran:N",
        )

        # Small-sample routes drawn last (topmost) among hit targets for easy hover; labels/hit layer above dots
        _hit_df = df.sort_values("sum_routes", ascending=True)
        _hit = alt.Chart(_hit_df).mark_circle(size=340, opacity=0.001).encode(
            x=alt.X("mean40_mph:Q", title=_x_title, scale=_x_scale, axis=alt.Axis(format=".2f")),
            y=alt.Y("yprr:Q", title=_y_title, scale=_y_scale),
            tooltip=_tooltip,
        )

        return (_bars + _leads + _pts + _labels + _hit).properties(
            width=880,
            height=500,
            title=alt.TitleParams(
                text=title_text,
                subtitle=subtitle_lines,
                fontSize=15,
                subtitleFontSize=11,
                anchor="start",
            ),
        ).configure_title(fontSize=15, anchor="start", subtitleFontSize=11)



    mo.md(
        "**Pooled WR+TE route scatter prep (new cells; earlier charts left untouched)**\n\n"
        "- Each dot = one `route_ran` with **WR and TE pooled** (RB excluded); position is no longer a series/axis.\n"
        "- Players without tracking 40 peak speed are excluded from both x and y on every route dot (same players feed x and y).\n"
        "- Qualifying routes unchanged: `route_ran` not null AND (`pass_result` C/I OR targeted `IN`). Speed from tracking max `s` in mph.\n"
        "- 20% pool (unchanged selection rule): " + wr_te_route_scatter_cut_str + "."
    )

    return (
        build_wr_te_route_scatter_chart,
        wr_te_route_scatter_cut_str,
        wr_te_route_scatter_min_routes_20,
        wr_te_route_scatter_unfiltered,
    )


@app.cell
def plot_wr_te_route_yprr_vs_mean40(
    build_wr_te_route_scatter_chart,
    mo,
    wr_te_route_scatter_unfiltered,
):

    _u_df = wr_te_route_scatter_unfiltered
    _u_chart = build_wr_te_route_scatter_chart(
        _u_df,
        "Route dots: mean 40 peak speed vs. YPRR — WR+TE pooled (C/I + targeted INT routes, NO 20% filter)",
        [
            "12 route dots (WR + TE pooled; RB excluded). x = mean tracking 40 peak (mph) of players on route (±1 SD bars); y = their YPRR on that route.",
            "Qualifying routes: route_ran not null AND (pass_result C/I OR targeted IN). Only players with tracking 40 included in x and y. Both axes zoomed (non-zero).",
            "Position mix differs by route (more TEs on FLAT/IN pulls x left). ANGLE (29 qualifying routes) and WHEEL (60) tiny route samples. Observational.",
        ],
    )

    mo.vstack([
        _u_chart,
        mo.ui.table(
            _u_df[[
                "route_ran", "n_players", "sum_routes", "sum_yards", "sum_targets",
                "yprr", "route_all_yprr", "route_all_routes", "mean40_mph", "median40_mph", "sd40_mph",
            ]].round(3).reset_index(drop=True),
            selection=None,
        ),
    ])

    return


@app.cell
def plot_wr_te_route_yprr_vs_mean40_min_routes_20(
    build_wr_te_route_scatter_chart,
    mo,
    wr_te_route_scatter_cut_str,
    wr_te_route_scatter_min_routes_20,
):

    _f_df = wr_te_route_scatter_min_routes_20
    _f_chart = build_wr_te_route_scatter_chart(
        _f_df,
        "Route dots: mean 40 peak speed vs. YPRR — WR+TE pooled (WITH position-level 20% min-routes filter)",
        [
            "Same 20% player pool as prior filtered chart (selected on overall qualifying routes per position): " + wr_te_route_scatter_cut_str + ".",
            "12 route dots (WR + TE pooled on kept players); routes split after selecting pool. Same axes as unfiltered chart for direct comparison.",
            "Qualifying routes: route_ran not null AND (pass_result C/I OR targeted IN). Both axes zoomed (non-zero). ANGLE/WHEEL tiny route samples. Observational.",
        ],
    )

    mo.vstack([
        _f_chart,
        mo.ui.table(
            _f_df[[
                "route_ran", "n_players", "sum_routes", "sum_yards", "sum_targets",
                "yprr", "route_all_yprr", "route_all_routes", "mean40_mph", "median40_mph", "sd40_mph",
            ]].round(3).reset_index(drop=True),
            selection=None,
        ),
    ])

    return


if __name__ == "__main__":
    app.run()
