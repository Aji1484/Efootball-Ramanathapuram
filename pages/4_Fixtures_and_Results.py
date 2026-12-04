import streamlit as st
from sqlalchemy import desc
from database.db import get_session
from database.models import Tournament, Fixture

st.set_page_config(page_title="Fixtures & Results", page_icon="⚔️", layout="wide")
st.title("⚔️ Matchday Fixtures & Live Scorecards")

user = st.session_state.get("user")
db = get_session()

try:
    tourneys = db.query(Tournament).order_by(desc(Tournament.id)).all()
    if not tourneys:
        st.info("No tournaments created yet.")
        st.stop()

    t_map = {f"{t.name} ({t.mode} • {t.status})": t for t in tourneys}
    tourney = t_map[st.selectbox("Select Tournament", list(t_map.keys()))]
    fixtures = db.query(Fixture).filter(Fixture.tournament_id == tourney.id).order_by(Fixture.id).all()

    tab1, tab2, tab3 = st.tabs(["🎮 Matchday Boards", "📝 Update Goals", "✅ Approve Results"])

    with tab1:
        if not fixtures:
            st.info("No fixtures scheduled yet.")
        for fx in fixtures:
            subs = sorted(fx.sub_matches, key=lambda s: s.match_number)
            ht = fx.home_goals if fx.home_goals is not None else 0
            at = fx.away_goals if fx.away_goals is not None else 0
            hp = 3 if (fx.home_goals is not None and ht > at) else (1 if (fx.home_goals is not None and ht == at) else 0)
            ap = 3 if (fx.away_goals is not None and at > ht) else (1 if (fx.home_goals is not None and ht == at) else 0)
            win = fx.home_team.name if (fx.home_goals is not None and ht > at) else (fx.away_team.name if (fx.away_goals is not None and at > ht) else ("DRAW" if fx.home_goals is not None else "PENDING"))

            st.markdown(f"### 📅 {fx.round_name} | 🏠 {fx.home_team.name} 🆚 {fx.away_team.name} ✈️ (`{fx.status}`)")
            wa = [f"⚜ *{tourney.name.upper()}*", f"📅 *{fx.round_name}*", f"🏠 *{fx.home_team.name}* 🆚 *{fx.away_team.name}* ✈️", "━━━━━━━━━━━━━━━━━━━━"]

            if subs:
                for sm in subs:
                    played = sm.home_goals is not None and sm.away_goals is not None
                    icon = ("✅" if sm.home_goals > sm.away_goals else ("🤝" if sm.home_goals == sm.away_goals else "❌")) if played else "⏳"
                    hg_s = str(sm.home_goals) if played else "  "
                    ag_s = str(sm.away_goals) if played else "  "
                    st.write(f"**MATCH [{sm.match_number}]** {icon} — **{sm.home_player_name}** `({hg_s})` 🆚 `({ag_s})` **{sm.away_player_name}**")
                    wa.append(f"๏ MATCH [{sm.match_number}] {icon}\n▪️ {sm.home_player_name} ({hg_s}) 🆚 ({ag_s}) {sm.away_player_name}")
            else:
                hg_s = str(fx.home_goals) if fx.home_goals is not None else "  "
                ag_s = str(fx.away_goals) if fx.away_goals is not None else "  "
                st.write(f"**{fx.home_team.name}** `({hg_s})` 🆚 `({ag_s})` **{fx.away_team.name}**")
                wa.append(f"▪️ {fx.home_team.name} ({hg_s}) 🆚 ({ag_s}) {fx.away_team.name}")

            if fx.home_subs or fx.away_subs:
                st.caption(f"🏠 Home Subs: {fx.home_subs or 'None'} | ✈️ Away Subs: {fx.away_subs or 'None'}")
                wa.append(f"🏠 HOME SUBS: {fx.home_subs or 'None'}\n✈️ AWAY SUBS: {fx.away_subs or 'None'}")

            st.info(f"⚽ **Goals:** {fx.home_team.name} ({ht}) - ({at}) {fx.away_team.name} | 📊 **Points:** ({hp}) - ({ap}) | 🌟 **MOTM:** {fx.motm or 'TBA'} | 🏆 **Winner:** {win}")
            wa.extend([f"🏠 GOALS: ({ht}) | PTS: ({hp})", f"✈️ GOALS: ({at}) | PTS: ({ap})", f"🌟 MOTM: ({fx.motm or 'TBA'})", f"🏆 WINNER: *{win}*"])
            with st.expander("📲 Copy WhatsApp Poster"):
                st.code("\n".join(wa), language="text")
            st.divider()

    with tab2:
        if not user or user["role"] not in ("Captain", "Admin", "Founder"):
            st.warning("Only Captains, Admins, and Founders can update scores.")
        elif fixtures:
            fmap = {f"#{fx.id} [{fx.round_name}] {fx.home_team.name} vs {fx.away_team.name}": fx for fx in fixtures}
            ch = fmap[st.selectbox("Select Fixture", list(fmap.keys()))]
            subs = sorted(ch.sub_matches, key=lambda s: s.match_number)
            with st.form("upd_fx"):
                edits = []
                if subs:
                    for sm in subs:
                        c1, c2, c3, c4 = st.columns([2, 1, 1, 2])
                        hp_e = c1.text_input(f"M{sm.match_number} Home", value=sm.home_player_name, key=f"hp{sm.id}")
                        hg_e = c2.text_input("Goals", value="" if sm.home_goals is None else str(sm.home_goals), placeholder="( )", key=f"hg{sm.id}")
                        ag_e = c3.text_input("Goals ", value="" if sm.away_goals is None else str(sm.away_goals), placeholder="( )", key=f"ag{sm.id}")
                        ap_e = c4.text_input(f"M{sm.match_number} Away", value=sm.away_player_name, key=f"ap{sm.id}")
                        edits.append((sm, hp_e, hg_e.strip(), ag_e.strip(), ap_e))
                else:
                    c1, c2 = st.columns(2)
                    dhg = c1.number_input("Home Goals", 0, 50, ch.home_goals or 0)
                    dag = c2.number_input("Away Goals", 0, 50, ch.away_goals or 0)
                s1, s2 = st.columns(2)
                ehs = s1.text_input("Home Subs", value=ch.home_subs or "")
                eas = s2.text_input("Away Subs", value=ch.away_subs or "")
                emotm = st.text_input("Man of the Match", value=ch.motm or "")
                done = st.checkbox("Mark Matchday Completed", value=True)
                if st.form_submit_button("💾 Save Result"):
                    if subs:
                        th, ta, any_p = 0, 0, False
                        for sm, hpe, hge, age, ape in edits:
                            sm.home_player_name, sm.away_player_name = hpe.strip() or sm.home_player_name, ape.strip() or sm.away_player_name
                            if hge.isdigit() and age.isdigit():
                                sm.home_goals, sm.away_goals = int(hge), int(age)
                                th += sm.home_goals
                                ta += sm.away_goals
                                any_p = True
                            else:
                                sm.home_goals, sm.away_goals = None, None
                        if any_p:
                            ch.home_goals, ch.away_goals = th, ta
                    else:
                        ch.home_goals, ch.away_goals = int(dhg), int(dag)
                    ch.home_subs, ch.away_subs, ch.motm = ehs.strip() or None, eas.strip() or None, emotm.strip() or None
                    ch.submitted_by_id = user["id"]
                    ch.status = ("Verified" if user["role"] in ("Admin", "Founder") else "Pending Approval") if done else "Scheduled"
                    db.commit()
                    st.success("Saved!")
                    st.rerun()

    with tab3:
        if user and user["role"] in ("Captain", "Admin", "Founder"):
            pend = [fx for fx in fixtures if fx.status == "Pending Approval"]
            if not pend:
                st.success("No pending approvals!")
            for fx in pend:
                st.write(f"**#{fx.id}** {fx.home_team.name} ({fx.home_goals}) - ({fx.away_goals}) {fx.away_team.name}")
                c1, c2 = st.columns(2)
                if c1.button("✅ Approve", key=f"va{fx.id}"):
                    fx.status, fx.approved_by_id = "Verified", user["id"]
                    db.commit()
                    st.rerun()
                if c2.button("❌ Reset", key=f"vr{fx.id}"):
                    fx.status = "Scheduled"
                    db.commit()
                    st.rerun()
finally:
    db.close()
