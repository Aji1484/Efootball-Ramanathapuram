import hmac
import hashlib
import streamlit as st
from database.db import get_session, hash_password, verify_password
from database.models import User, Team, TeamMember

st.set_page_config(page_title="Register & Login | Ramanathapuram eFootball", page_icon="🔐", layout="centered")

try:
    with open("assets/style.css", "r", encoding="utf-8") as f:
        st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)
except FileNotFoundError:
    pass


def set_persistent_login(user_obj):
    secret = st.secrets.get("FOUNDER_PIN", "ramnad_secret").encode("utf-8")
    sig = hmac.new(secret, user_obj.username.encode("utf-8"), hashlib.sha256).hexdigest()[:16]
    st.query_params["auth"] = f"{user_obj.username}:{sig}"
    st.session_state["user"] = {
        "id": user_obj.id,
        "username": user_obj.username,
        "in_game_name": user_obj.in_game_name,
        "town": user_obj.town,
        "role": user_obj.role,
        "requested_role": user_obj.requested_role,
        "approval_status": user_obj.approval_status,
    }


st.title("🔐 Player, Captain & Admin Portal")
st.caption("Create your official Ramanathapuram eFootball profile or sign in to manage matches and teams.")

if "user" in st.session_state and st.session_state["user"]:
    u = st.session_state["user"]
    st.success(f"Logged in as **{u['in_game_name']}** (`@{u['username']}`) — Role: **{u['role']}** ({u['approval_status']})")
    if u["approval_status"] == "Pending":
        st.warning(
            f"Your request for **{u['requested_role']}** privileges is currently **Pending Founder/Admin Approval** inside the website. "
            "You already have full Player access while waiting!"
        )
    if st.button("🚪 Sign Out"):
        st.session_state["user"] = None
        st.query_params.clear()
        st.rerun()
    st.stop()

tab_login, tab_register = st.tabs(["🔑 Sign In", "📝 Create New Account"])

with tab_login:
    with st.form("login_form"):
        username = st.text_input("Username").strip().lower()
        password = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Sign In", use_container_width=True)

        if submitted:
            if not username or not password:
                st.error("Please enter both username and password.")
            else:
                db = get_session()
                try:
                    user = db.query(User).filter(User.username == username).first()
                    if user and verify_password(password, user.password_hash):
                        set_persistent_login(user)
                        st.rerun()
                    else:
                        st.error("Invalid username or password.")
                finally:
                    db.close()

with tab_register:
    with st.form("register_form"):
        st.markdown("#### 1. Player Details")
        col1, col2 = st.columns(2)
        with col1:
            new_username = st.text_input("Login Username (no spaces)*").strip().lower()
            in_game_name = st.text_input("eFootball In-Game Name (IGN)*").strip()
            town = st.selectbox(
                "Town / Area in Ramanathapuram District*",
                [
                    "Ramanathapuram",
                    "Keelakarai",
                    "Paramakudi",
                    "Rameswaram",
                    "Thiruvadanai",
                    "Mudukulathur",
                    "Kamuthi",
                    "Kadaladi",
                    "Mandapam",
                    "Other / Guest Town",
                ],
            )
        with col2:
            new_password = st.text_input("Create Password*", type="password")
            confirm_password = st.text_input("Confirm Password*", type="password")

        st.markdown("#### 2. Account Role Selection")
        role_choice = st.selectbox(
            "Select Your Role",
            [
                "Player (Instant Access)",
                "Captain (Requires In-Website Admin Approval)",
                "Admin (Requires In-Website Founder Approval)",
                "Founder (Master Creator PIN Required)",
            ],
        )
        founder_pin_input = st.text_input(
            "Founder PIN (Only if registering as Founder)",
            type="password",
            help="Leave blank unless you are the website creator.",
        )

        reg_submit = st.form_submit_button("Create Official Profile & Sign In", use_container_width=True)

        if reg_submit:
            if not all([new_username, in_game_name, new_password]):
                st.error("Please fill out all required (*) fields.")
            elif " " in new_username:
                st.error("Username cannot contain spaces.")
            elif new_password != confirm_password:
                st.error("Passwords do not match.")
            else:
                db = get_session()
                try:
                    existing = db.query(User).filter(User.username == new_username).first()
                    if existing:
                        st.error("That Username is already taken! Please choose another.")
                    else:
                        assigned_role = "Player"
                        requested_role = "Player"
                        status = "Approved"

                        if role_choice.startswith("Founder"):
                            if founder_pin_input == st.secrets.get("FOUNDER_PIN", ""):
                                assigned_role = "Founder"
                                requested_role = "Founder"
                                status = "Approved"
                            else:
                                st.error("Incorrect Founder PIN!")
                                st.stop()
                        elif role_choice.startswith("Captain"):
                            assigned_role = "Player"
                            requested_role = "Captain"
                            status = "Pending"
                        elif role_choice.startswith("Admin"):
                            assigned_role = "Player"
                            requested_role = "Admin"
                            status = "Pending"

                        user = User(
                            username=new_username,
                            in_game_name=in_game_name,
                            town=town,
                            password_hash=hash_password(new_password),
                            role=assigned_role,
                            requested_role=requested_role,
                            approval_status=status,
                        )
                        db.add(user)
                        db.flush()

                        solo_team = Team(
                            name=f"{in_game_name} ({new_username})",
                            tag=new_username[:4].upper(),
                            town=town,
                            captain_id=user.id,
                            is_solo_profile=True,
                        )
                        db.add(solo_team)
                        db.flush()
                        db.add(TeamMember(team_id=solo_team.id, user_id=user.id))

                        db.commit()
                        set_persistent_login(user)
                        st.rerun()
                finally:
                    db.close()
