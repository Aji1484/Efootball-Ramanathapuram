import streamlit as st
from sqlalchemy import desc
from database.db import get_session
from database.models import User, Team, Tournament, Fixture

st.markdown(
    """
    <div class="hero-box">
        <div class="hero-title">⚽ RAMANATHAPURAM eFOOTBALL</div>
        <div class="hero-sub">
            The Official Esports Arena for Ramanathapuram, Keelakarai, Paramakudi, Rameswaram & Nearby Towns.<br>
            <b>1v1 Solo Leagues • 2v2 to 10v10 Clan Wars • Quick Knockout Cups • Live Matchmaking</b>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

db = get_session()
try:
    total_players = db.query(User).filter(User.approval_status == "Approved").count()
    total_teams = db.query(Team).filter(Team.is_solo_profile == False).count()
    active_tourneys = db.query(Tournament).filter(Tournament.status == "Active").count()
    completed_matches = db.query(Fixture).filter(Fixture.status == "Verified").count()

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("🎮 Registered Players", total_players)
    c2.metric("🛡️ Active Clans / Teams", total_teams)
    c3.metric("🏆 Ongoing Tournaments", active_tourneys)
    c4.metric("✅ Verified Matches", completed_matches)

    st.divider()

    col_left, col_right = st.columns([1.3, 1])

    with col_left:
        st.subheader("🔥 Quick Cup & Champions Spotlight")
        recent_champs = (
            db.query(Tournament)
            .filter(Tournament.status == "Completed")
            .order_by(desc(Tournament.id))
            .limit(3)
            .all()
        )
        if recent_champs:
            for t in recent_champs:
                st.markdown(
                    f"""
                    <div class="trophy-card">
                        <div style="color:#FFD700; font-weight:800; font-size:1.1rem;">
                            🏆 {t.name} ({t.mode} • {t.format_type})
                        </div>
                        <div style="margin-top:8px;">
                            🥇 <b>Champion:</b> {t.champion_name or 'TBA'} &nbsp;|&nbsp;
                            🥈 <b>Runner-Up:</b> {t.runner_up_name or 'TBA'}<br>
                            👟 <b>Golden Boot / MVP:</b> {t.golden_boot_player or 'TBA'}
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
        else:
            st.markdown(
                """
                <div class="trophy-card">
                    <div style="color:#FFD700; font-weight:800;">🏆 Hall of Champions Ready!</div>
                    <div style="color:#CBD5E1; margin-top:6px;">
                        As soon as your first Quick Cup or League concludes, winners, runners-up, and Golden Boot MVPs will be showcased right here.
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        st.subheader("⚔️ Active Leagues & Cups")
        live_t = db.query(Tournament).filter(Tournament.status == "Active").order_by(desc(Tournament.id)).all()
        if live_t:
            for t in live_t:
                st.markdown(
                    f"""
                    <div class="esports-card">
                        <b>{t.name}</b> — <span style="color:#38BDF8;">{t.mode}</span> ({t.format_type})<br>
                        <small style="color:#94A3B8;">{t.rules}</small>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
        else:
            st.info("No active tournaments yet. Founders & Admins can create 1v1 to 10v10 tournaments in the Admin Panel!")

    with col_right:
        st.subheader("📅 Latest Match Results & Fixtures")
        recent_fixtures = db.query(Fixture).order_by(desc(Fixture.updated_at)).limit(6).all()
        if recent_fixtures:
            for fx in recent_fixtures:
                score_txt = (
                    f"<b style='color:#FFD700;'>{fx.home_goals} - {fx.away_goals}</b>"
                    if fx.home_goals is not None
                    else "<span style='color:#38BDF8;'>VS</span>"
                )
                status_badge = "✅" if fx.status == "Verified" else ("⏳" if fx.status == "Pending Approval" else "🗓️")
                st.markdown(
                    f"""
                    <div class="esports-card">
                        <small style="color:#94A3B8;">{status_badge} {fx.tournament.name} ({fx.tournament.mode}) • {fx.round_name}</small><br>
                        <div style="font-size:1.05rem; margin-top:4px;">
                            <b>{fx.home_team.name}</b> &nbsp; {score_txt} &nbsp; <b>{fx.away_team.name}</b>
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
        else:
            st.info("No fixtures scheduled yet.")

        st.subheader("🏟️ Host Your Own Tournament (Coming Soon)")
        st.markdown(
            """
            <div class="esports-card">
                <b>Want to organize your own local cup on our platform?</b><br>
                <small style="color:#CBD5E1;">
                    Our database is built for multi-organizer hosting. Soon, approved community hosts will be able to rent dedicated tournament slots with automated tables and fixtures!
                </small>
            </div>
            """,
            unsafe_allow_html=True,
        )
finally:
    db.close()
