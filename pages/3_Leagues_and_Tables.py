import pandas as pd
import streamlit as st
from sqlalchemy import desc
from database.db import get_session
from database.models import Tournament, TournamentEntry, Fixture, GoalLog

st.set_page_config(page_title="Leagues & Standings | Ramanathapuram eFootball", page_icon="📊", layout="wide")

try:
    with open("assets/style.css", "r", encoding="utf-8") as f:
        st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)
except FileNotFoundError:
    pass

st.title("📊 Live League Standings & Mode Statistics")
st.caption("Filter by tournament mode (1v1 up to 10v10) to inspect points tables, goal difference, and Golden Boot stats.")

db = get_session()
try:
    all_tourneys = db.query(Tournament).order_by(desc(Tournament.id)).all()
    if not all_tourneys:
        st.info("No tournaments created yet. Founders & Admins can create tournaments in the Admin Panel.")
        st.stop()

    # Filter by Mode (1v1 .. 10v10)
    modes_available = ["All Modes"] + sorted(list({t.mode for t in all_tourneys}))
    col_f1, col_f2 = st.columns([1, 2])
    with col_f1:
        selected_mode = st.selectbox("Filter by Mode", modes_available)

    filtered_tourneys = (
        all_tourneys
        if selected_mode == "All Modes"
        else [t for t in all_tourneys if t.mode == selected_mode]
    )

    with col_f2:
        tourney_map = {f"{t.name} ({t.mode} • {t.format_type} - {t.status})": t for t in filtered_tourneys}
        selected_label = st.selectbox("Select Tournament / League", list(tourney_map.keys()))
        tourney = tourney_map[selected_label]

    st.divider()

    # Build Standings Dynamically from Verified Fixtures
    entries = db.query(TournamentEntry).filter(TournamentEntry.tournament_id == tourney.id).all()
    verified_fixtures = (
        db.query(Fixture)
        .filter(Fixture.tournament_id == tourney.id, Fixture.status == "Verified")
        .all()
    )

    stats = {}
    for e in entries:
        stats[e.team_id] = {
            "Team / Player": e.team.name,
            "Town": e.team.town,
            "MP": 0,
            "W": 0,
            "D": 0,
            "L": 0,
            "GF": 0,
            "GA": 0,
            "GD": 0,
            "PTS": 0,
        }

    for fx in verified_fixtures:
        if fx.home_goals is None or fx.away_goals is None:
            continue
        for tid in (fx.home_team_id, fx.away_team_id):
            if tid not in stats:
                t_obj = fx.home_team if tid == fx.home_team_id else fx.away_team
                stats[tid] = {
                    "Team / Player": t_obj.name,
                    "Town": t_obj.town,
                    "MP": 0, "W": 0, "D": 0, "L": 0, "GF": 0, "GA": 0, "GD": 0, "PTS": 0,
                }

        h = stats[fx.home_team_id]
        a = stats[fx.away_team_id]
        hg, ag = fx.home_goals, fx.away_goals

        h["MP"] += 1
        a["MP"] += 1
        h["GF"] += hg
        h["GA"] += ag
        a["GF"] += ag
        a["GA"] += hg

        if hg > ag:
            h["W"] += 1
            h["PTS"] += 3
            a["L"] += 1
        elif ag > hg:
            a["W"] += 1
            a["PTS"] += 3
            h["L"] += 1
        else:
            h["D"] += 1
            a["D"] += 1
            h["PTS"] += 1
            a["PTS"] += 1

    for row in stats.values():
        row["GD"] = row["GF"] - row["GA"]

    col_table, col_scorers = st.columns([2, 1])

    with col_table:
        st.subheader(f"🏆 {tourney.name} — Standings Table")
        if stats:
            df = pd.DataFrame(list(stats.values()))
            df = df.sort_values(by=["PTS", "GD", "GF"], ascending=[False, False, False]).reset_index(drop=True)
            df.index = df.index + 1
            df.index.name = "Rank"
            st.dataframe(df, use_container_width=True)
        else:
            st.warning("No teams or players have been enrolled in this tournament yet.")

    with col_scorers:
        st.subheader("👟 Top Scorers & Assists")
        logs = db.query(GoalLog).filter(GoalLog.tournament_id == tourney.id).all()
        if logs:
            scorer_agg = {}
            for log in logs:
                pname = f"{log.player.in_game_name} (@{log.player.username})"
                if pname not in scorer_agg:
                    scorer_agg[pname] = {"Player": pname, "Goals": 0, "Assists": 0}
                scorer_agg[pname]["Goals"] += log.goals
                scorer_agg[pname]["Assists"] += log.assists

            sdf = pd.DataFrame(list(scorer_agg.values()))
            sdf = sdf.sort_values(by=["Goals", "Assists"], ascending=[False, False]).reset_index(drop=True)
            sdf.index = sdf.index + 1
            st.dataframe(sdf, use_container_width=True)
        else:
            st.info("No individual goals logged for this tournament yet.")
finally:
    db.close()
