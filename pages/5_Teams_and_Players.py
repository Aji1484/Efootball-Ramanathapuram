import streamlit as st
from database.db import get_session
from database.models import User, Team, TeamMember

st.set_page_config(page_title="Teams & Players | Ramanathapuram eFootball", page_icon="🛡️", layout="wide")

try:
    with open("assets/style.css", "r", encoding="utf-8") as f:
        st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)
except FileNotFoundError:
    pass

st.title("🛡️ Registered Clans, Squads & Players Directory")
st.caption("Browse all registered eFootball players in Ramanathapuram district and manage clan rosters for 2v2–10v10.")

user = st.session_state.get("user")
db = get_session()

try:
    tab_teams, tab_players, tab_manage = st.tabs([
        "🛡️ Clans & Squads (2v2 – 10v10)",
        "🎮 Registered Players (1v1 Directory)",
        "➕ Create / Manage My Clan (Captains & Admins)",
    ])

    with tab_teams:
        clans = db.query(Team).filter(Team.is_solo_profile == False).order_by(Team.name).all()
        if not clans:
            st.info("No multi-player Clans registered yet. Approved Captains can create their team in the third tab!")
        else:
            for clan in clans:
                member_names = [f"{m.user.in_game_name} (@{m.user.username})" for m in clan.members]
                st.markdown(
                    f"""
                    <div class="esports-card">
                        <div style="display:flex; justify-content:space-between;">
                            <span style="font-size:1.2rem; font-weight:800; color:#FFD700;">[{clan.tag}] {clan.name}</span>
                            <span style="color:#38BDF8;">📍 {clan.town} • {len(clan.members)} Players</span>
                        </div>
                        <div style="margin-top:6px; color:#CBD5E1;">
                            <b>Captain:</b> {clan.captain.in_game_name} (@{clan.captain.username})<br>
                            <b>Squad Roster:</b> {', '.join(member_names) if member_names else 'No players added yet'}
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

    with tab_players:
        search_q = st.text_input("🔍 Search Player by In-Game Name, Username, or Town").strip().lower()
        players = db.query(User).order_by(User.in_game_name).all()

        if search_q:
            players = [
                p for p in players
                if search_q in p.in_game_name.lower()
                or search_q in p.username.lower()
                or search_q in p.town.lower()
            ]

        if not players:
            st.info("No matching players found.")
        else:
            cols = st.columns(3)
            for idx, p in enumerate(players):
                role_badge = f"badge-{p.role.lower()}"
                with cols[idx % 3]:
                    st.markdown(
                        f"""
                        <div class="esports-card">
                            <div style="font-size:1.1rem; font-weight:800;">{p.in_game_name}</div>
                            <div style="color:#94A3B8; font-size:0.85rem; margin-bottom:8px;">@{p.username} • 📍 {p.town}</div>
                            <span class="{role_badge}">{p.role.upper()}</span>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )

    with tab_manage:
        if not user or user["role"] not in ("Captain", "Admin", "Founder"):
            st.warning("Only approved **Captains**, **Admins**, and **Founders** can create and manage multi-player teams.")
        else:
            st.subheader("🆕 Register a New Team / Clan (For 2v2 up to 10v10)")
            with st.form("create_clan_form"):
                c1, c2, c3 = st.columns([2, 1, 1.5])
                with c1:
                    clan_name = st.text_input("Team / Clan Name* (e.g., Keelakarai Strikers)").strip()
                with c2:
                    clan_tag = st.text_input("Short Tag* (3-5 letters, e.g., KKS)").strip().upper()
                with c3:
                    clan_town = st.text_input("Home Town", value=user["town"]).strip()

                create_btn = st.form_submit_button("Create Clan", use_container_width=True)
                if create_btn:
                    if not clan_name or not clan_tag:
                        st.error("Team Name and Short Tag are required.")
                    elif db.query(Team).filter(Team.name == clan_name).first():
                        st.error("A team with that name already exists!")
                    else:
                        new_team = Team(
                            name=clan_name,
                            tag=clan_tag[:6],
                            town=clan_town or "Ramanathapuram",
                            captain_id=user["id"],
                            is_solo_profile=False,
                        )
                        db.add(new_team)
                        db.flush()
                        db.add(TeamMember(team_id=new_team.id, user_id=user["id"]))
                        db.commit()
                        st.success(f"Clan **[{clan_tag}] {clan_name}** created! Add your squad members below.")
                        st.rerun()

            st.divider()
            st.subheader("👥 Add Registered Players to Your Squad")
            my_teams = (
                db.query(Team).filter(Team.is_solo_profile == False).all()
                if user["role"] in ("Admin", "Founder")
                else db.query(Team).filter(Team.is_solo_profile == False, Team.captain_id == user["id"]).all()
            )

            if not my_teams:
                st.info("You don't own any multi-player teams yet. Create one above!")
            else:
                team_map = {f"[{t.tag}] {t.name}": t for t in my_teams}
                chosen_team = team_map[st.selectbox("Select Team", list(team_map.keys()))]

                all_users = db.query(User).order_by(User.in_game_name).all()
                existing_member_ids = {m.user_id for m in chosen_team.members}
                available_users = [u for u in all_users if u.id not in existing_member_ids]

                if available_users:
                    user_map = {f"{u.in_game_name} (@{u.username} • {u.town})": u.id for u in available_users}
                    selected_player_label = st.selectbox("Select Registered Player to Recruit", list(user_map.keys()))
                    if st.button("➕ Add Player to Roster"):
                        db.add(TeamMember(team_id=chosen_team.id, user_id=user_map[selected_player_label]))
                        db.commit()
                        st.success("Player added to squad!")
                        st.rerun()
                else:
                    st.info("All registered players are already in this team!")
finally:
    db.close()
