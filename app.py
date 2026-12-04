import hmac
import hashlib
import streamlit as st
from database.db import get_session
from database.models import User

st.set_page_config(
    page_title="Ramanathapuram eFootball | Official Esports Hub",
    page_icon="⚽",
    layout="wide",
    initial_sidebar_state="expanded",
)

try:
    with open("assets/style.css", "r", encoding="utf-8") as f:
        st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)
except FileNotFoundError:
    pass


def make_auth_token(username: str) -> str:
    secret = st.secrets.get("FOUNDER_PIN", "ramnad_secret").encode("utf-8")
    sig = hmac.new(secret, username.encode("utf-8"), hashlib.sha256).hexdigest()[:16]
    return f"{username}:{sig}"


def restore_user_from_token():
    token = st.query_params.get("auth")
    if not token or ":" not in token:
        return None
    username, sig = token.split(":", 1)
    if hmac.compare_digest(make_auth_token(username), token):
        db = get_session()
        try:
            u = db.query(User).filter(User.username == username).first()
            if u:
                return {
                    "id": u.id,
                    "username": u.username,
                    "in_game_name": u.in_game_name,
                    "town": u.town,
                    "role": u.role,
                    "requested_role": u.requested_role,
                    "approval_status": u.approval_status,
                }
        finally:
            db.close()
    return None


if "user" not in st.session_state or st.session_state["user"] is None:
    st.session_state["user"] = restore_user_from_token()

with st.sidebar:
    st.markdown(
        """
        <div style="padding: 8px 6px 14px 6px; border-bottom: 1px solid rgba(255,215,0,0.2); margin-bottom: 10px;">
            <div style="font-size: 1.2rem; font-weight: 800; color: #FFD700; letter-spacing: 0.5px;">
                ⚽ RAMANATHAPURAM
            </div>
            <div style="font-size: 0.85rem; font-weight: 700; color: #38BDF8; letter-spacing: 1.5px;">
                eFOOTBALL ARENA
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

pages = {
    "🏟️ ARENA": [
        st.Page("home.py", title="Home Dashboard", icon="🏠", default=True),
        st.Page("pages/1_Register_and_Login.py", title="Register & Login", icon="🔐"),
    ],
    "🏆 COMPETITIONS": [
        st.Page("pages/2_Quick_Tournaments.py", title="Quick Tournaments", icon="⚡"),
        st.Page("pages/3_Leagues_and_Tables.py", title="Leagues & Tables", icon="📊"),
        st.Page("pages/4_Fixtures_and_Results.py", title="Fixtures & Results", icon="⚔️"),
    ],
    "🛡️ COMMUNITY & CONTROL": [
        st.Page("pages/5_Teams_and_Players.py", title="Teams & Players", icon="🛡️"),
        st.Page("pages/6_Community_Chat_and_Friendlies.py", title="Community Chat & Friendlies", icon="💬"),
        st.Page("pages/7_Admin_and_Captain_Panel.py", title="Admin & Captain Panel", icon="⚙️"),
    ],
}

pg = st.navigation(pages)

with st.sidebar:
    st.divider()
    if st.session_state["user"]:
        u = st.session_state["user"]
        role_class = f"badge-{u['role'].lower()}"
        st.markdown(
            f"""
            <div class="esports-card" style="padding:12px;">
                <div style="font-weight:800; font-size:1rem;">{u['in_game_name']}</div>
                <div style="color:#94A3B8; font-size:0.8rem; margin-bottom:6px;">@{u['username']} • 📍 {u['town']}</div>
                <span class="{role_class}">{u['role'].upper()}</span>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if st.button("🚪 Sign Out", use_container_width=True):
            st.session_state["user"] = None
            st.query_params.clear()
            st.rerun()
    else:
        st.caption("👤 Browsing as **Guest** — Sign in via **Register & Login** to play.")

pg.run()
