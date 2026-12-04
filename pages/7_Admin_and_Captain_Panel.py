import streamlit as st
from sqlalchemy import desc
from database.db import get_session
from database.models import User, Team, Tournament, TournamentEntry, Fixture, SubMatch

st.set_page_config(page_title="Admin & Captain Panel", page_icon="⚙️", layout="wide")
st.title("⚙️ Founder, Admin & Captain Command Center")

user = st.session_state.get("user")
if not user or user["role"] not in ("Founder", "Admin", "Captain"):
    st.error("🔒 Access Denied: Only Founders, Admins, and Captains can open this panel.")
    st.stop()

db = get_session()
try:
    is_founder = user["role"] == "Founder"
    is_admin = user["role"] in ("Founder", "Admin")
    t1, t2, t3, t4, t5 = st.tabs(["🛡️ Approvals", "🏆 Create Cup", "📋 Add Teams", "⚔️ Create Fixture", "🥇 Crown Winner"])

    with t1:
        pending = db.query(User).filter(User.approval_status == "Pending").all()
        if not pending:
            st.success("No pending requests!")
        for pu in pending:
            if is_founder or (is_admin and pu.requested_role == "Captain"):
                st.write(f"**{pu.in_game_name}** (@{pu.username}) → **{pu.requested_role}**")
                c1, c2 = st.columns(2)
                if c1.button("✅ Approve", key=f"a_{pu.id}"):
                    pu.role, pu.approval_status = pu.requested_role, "Approved"
                    db.commit()
                    st.rerun()
                if c2.button("❌ Reject", key=f"r_{pu.id}"):
                    pu.approval_status = "Rejected"
                    db.commit()
                    st.rerun()
        if is_founder:
            st.divider()
            others = db.query(User).filter(User.id != user["id"]).all()
            if others:
                umap = {f"{u.in_game_name} ({u.role})": u for u in others}
                tu = umap[st.selectbox("Select User", list(umap.keys()))]
                nr = st.selectbox("New Role", ["Player", "Captain", "Admin"])
                if st.button("Update Role"):
                    tu.role, tu.approval_status = nr, "Approved"
                    db.commit()
                    st.rerun()

    with t2:
        if is_admin:
            with st.form("new_cup"):
                name = st.text_input("Tournament Name*").strip()
                c1, c2 = st.columns(2)
                mode = c1.selectbox("Mode*", ["1v1", "2v2", "3v3", "4v4", "5v5", "6v6", "7v7", "8v8", "9v9", "10v10"])
                fmt = c2.selectbox("Format*", ["League", "Quick Cup"])
                rules = st.text_area("Rules", value="6 Mins | Standard Form")
                if st.form_submit_button("Create Tournament") and name:
                    db.add(Tournament(name=name, mode=mode, format_type=fmt, rules=rules, organizer_id=user["id"]))
                    db.commit()
                    st.success("Created!")
                    st.rerun()

    with t3:
        active = db.query(Tournament).filter(Tournament.status == "Active").order_by(desc(Tournament.id)).all()
        if active:
            tmap = {f"{t.name} ({t.mode})": t for t in active}
            st_obj = tmap[st.selectbox("Tournament", list(tmap.keys()), key="et")]
            with st.form("add_names"):
                raw = st.text_area("Type Team/Player Names (one per line, no registration needed)")
                if st.form_submit_button("Add to Tournament"):
                    for line in [x.strip() for x in raw.splitlines() if x.strip()]:
                        tm = db.query(Team).filter(Team.name.ilike(line)).first()
                        if not tm:
                            tm = Team(name=line, tag=line[:4].upper(), captain_id=user["id"], is_solo_profile=(st_obj.mode == "1v1"))
                            db.add(tm)
                            db.flush()
                        if not db.query(TournamentEntry).filter_by(tournament_id=st_obj.id, team_id=tm.id).first():
                            db.add(TournamentEntry(tournament_id=st_obj.id, team_id=tm.id))
                    db.commit()
                    st.rerun()

    with t4:
        active = db.query(Tournament).filter(Tournament.status == "Active").order_by(desc(Tournament.id)).all()
        if active:
            tmap = {f"{t.name} ({t.mode})": t for t in active}
            fxt = tmap[st.selectbox("Tournament", list(tmap.keys()), key="ft")]
            with st.form("mk_fx"):
                c1, c2, c3 = st.columns([2, 2, 1])
                hn = c1.text_input("Home Team/Player*").strip()
                an = c2.text_input("Away Team/Player*").strip()
                rnd = c3.text_input("Matchday", value="MATCHDAY : 1").strip()
                boards = int(fxt.mode.split("v")[0]) if "v" in fxt.mode else 1
                subs_in = []
                if boards > 1:
                    for i in range(1, boards + 1):
                        s1, s2 = st.columns(2)
                        subs_in.append((i, s1.text_input(f"M{i} Home", key=f"h{i}"), s2.text_input(f"M{i} Away", key=f"a{i}")))
                    sc1, sc2 = st.columns(2)
                    hs = sc1.text_input("Home Subs")
                    asub = sc2.text_input("Away Subs")
                else:
                    hs, asub = "", ""
                if st.form_submit_button("Publish Fixture") and hn and an and hn.lower() != an.lower():
                    tobjs = []
                    for nm in (hn, an):
                        tm = db.query(Team).filter(Team.name.ilike(nm)).first()
                        if not tm:
                            tm = Team(name=nm, tag=nm[:4].upper(), captain_id=user["id"], is_solo_profile=(boards == 1))
                            db.add(tm)
                            db.flush()
                        if not db.query(TournamentEntry).filter_by(tournament_id=fxt.id, team_id=tm.id).first():
                            db.add(TournamentEntry(tournament_id=fxt.id, team_id=tm.id))
                        tobjs.append(tm)
                    fx = Fixture(tournament_id=fxt.id, round_name=rnd, home_team_id=tobjs[0].id, away_team_id=tobjs[1].id, home_subs=hs or None, away_subs=asub or None)
                    db.add(fx)
                    db.flush()
                    for idx, hp, ap in subs_in:
                        if hp.strip() or ap.strip():
                            db.add(SubMatch(fixture_id=fx.id, match_number=idx, home_player_name=hp.strip() or "TBA", away_player_name=ap.strip() or "TBA"))
                    db.commit()
                    st.success("Fixture Published!")
                    st.rerun()

    with t5:
        active = db.query(Tournament).filter(Tournament.status == "Active").order_by(desc(Tournament.id)).all()
        if is_admin and active:
            tmap = {f"{t.name} ({t.mode})": t for t in active}
            ct = tmap[st.selectbox("Finalize Cup", list(tmap.keys()), key="ct")]
            with st.form("win_f"):
                ch = st.text_input("Champion*")
                ru = st.text_input("Runner-Up")
                gb = st.text_input("Golden Boot / MVP")
                if st.form_submit_button("Crown Champion") and ch.strip():
                    ct.champion_name, ct.runner_up_name, ct.golden_boot_player, ct.status = ch.strip(), ru.strip() or "TBA", gb.strip() or "TBA", "Completed"
                    db.commit()
                    st.rerun()
finally:
    db.close()
