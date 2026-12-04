import streamlit as st
from sqlalchemy import desc
from database.db import get_session
from database.models import Tournament, TournamentEntry, Fixture

st.set_page_config(page_title="Quick Tournaments | Ramanathapuram eFootball", page_icon="⚡", layout="wide")

try:
    with open("assets/style.css", "r", encoding="utf-8") as f:
        st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)
except FileNotFoundError:
    pass

st.title("⚡ Quick Tournaments & Champions Arena")
st.caption("Fast-paced knockout cups, weekend blitz tournaments, and Ramanathapuram's official Hall of Champions.")

db = get_session()
try:
    tab_live, tab_hall = st.tabs(["🔥 Ongoing Quick Cups", "🏆 Hall of Champions (Past Winners)"])

    with tab_live:
        quick_active = (
            db.query(Tournament)
            .filter(Tournament.format_type == "Quick Cup", Tournament.status == "Active")
            .order_by(desc(Tournament.id))
            .all()
        )
        if not quick_active:
            st.info("No Quick Cup running right now. Check back soon or ask an Admin/Captain to launch one!")
        else:
            for cup in quick_active:
                entries = db.query(TournamentEntry).filter(TournamentEntry.tournament_id == cup.id).all()
                fixtures = db.query(Fixture).filter(Fixture.tournament_id == cup.id).order_by(Fixture.id).all()

                st.markdown(
                    f"""
                    <div class="trophy-card">
                        <div style="font-size:1.35rem; font-weight:800; color:#FFD700;">
                            ⚡ {cup.name} — <span style="color:#38BDF8;">{cup.mode}</span>
                        </div>
                        <div style="color:#CBD5E1; margin-top:4px;">
                            <b>Registered Contenders:</b> {len(entries)} &nbsp;|&nbsp;
                            <b>Matches Scheduled:</b> {len(fixtures)}
                        </div>
                        <div style="color:#94A3B8; font-size:0.9rem; margin-top:6px;">
                            📜 <b>Rules:</b> {cup.rules}
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

                with st.expander(f"📋 View Bracket & Participants for {cup.name}", expanded=True):
                    c1, c2 = st.columns([1, 1.5])
                    with c1:
                        st.markdown("**🛡️ Contenders**")
                        if entries:
                            for idx, e in enumerate(entries, 1):
                                st.write(f"{idx}. **{e.team.name}** (`{e.team.town}`)")
                        else:
                            st.caption("No participants added yet.")
                    with c2:
                        st.markdown("**⚔️ Knockout Fixtures**")
                        if fixtures:
                            for fx in fixtures:
                                score = (
                                    f"**{fx.home_goals} - {fx.away_goals}**"
                                    if fx.home_goals is not None
                                    else "`VS`"
                                )
                                st.write(f"• *[{fx.round_name}]* {fx.home_team.name} {score} {fx.away_team.name} — `{fx.status}`")
                        else:
                            st.caption("Fixtures will appear once the draw is generated.")

    with tab_hall:
        completed_cups = (
            db.query(Tournament)
            .filter(Tournament.status == "Completed")
            .order_by(desc(Tournament.id))
            .all()
        )
        if not completed_cups:
            st.info("No completed tournaments archived yet. Once an Admin crowns a champion, their trophy card appears here forever!")
        else:
            for c in completed_cups:
                st.markdown(
                    f"""
                    <div class="trophy-card">
                        <div style="display:flex; justify-content:space-between; align-items:center;">
                            <span style="font-size:1.3rem; font-weight:800; color:#FFD700;">🏆 {c.name}</span>
                            <span class="badge-admin">{c.mode} • {c.format_type}</span>
                        </div>
                        <hr style="border-color:rgba(255,215,0,0.2); margin:10px 0;">
                        <div style="font-size:1.05rem; line-height:1.8;">
                            🥇 <b>CHAMPION:</b> <span style="color:#FFD700; font-weight:800;">{c.champion_name or 'TBA'}</span><br>
                            🥈 <b>RUNNER-UP:</b> {c.runner_up_name or 'TBA'}<br>
                            👟 <b>GOLDEN BOOT / MVP:</b> {c.golden_boot_player or 'TBA'}
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
finally:
    db.close()
