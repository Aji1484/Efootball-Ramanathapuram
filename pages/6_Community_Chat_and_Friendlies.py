import streamlit as st
from sqlalchemy import desc
from database.db import get_session
from database.models import ChatMessage

st.set_page_config(page_title="Community Chat & Friendlies | Ramanathapuram eFootball", page_icon="💬", layout="wide")

try:
    with open("assets/style.css", "r", encoding="utf-8") as f:
        st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)
except FileNotFoundError:
    pass

st.title("💬 Community Lobby & Friendly Matchmaking Hub")
st.caption("Chat with Ramanathapuram eFootball players, drop Match Room IDs, and organize instant 1v1 to 10v10 friendlies.")

user = st.session_state.get("user")
db = get_session()

try:
    col_chat, col_friendly = st.columns([1.4, 1])

    # Left: Community Chat
    with col_chat:
        header_c1, header_c2 = st.columns([3, 1])
        with header_c1:
            channel = st.selectbox("Select Chat Room", ["General Lobby", "Friendly Matchmaking", "Captain & Admin Lounge"])
        with header_c2:
            st.write("")
            if st.button("🔄 Refresh Chat", use_container_width=True):
                st.rerun()

        if channel == "Captain & Admin Lounge" and (not user or user["role"] not in ("Captain", "Admin", "Founder")):
            st.warning("🔒 This lounge is restricted to approved **Captains**, **Admins**, and **Founders**.")
        else:
            messages = (
                db.query(ChatMessage)
                .filter(ChatMessage.channel == channel)
                .order_by(desc(ChatMessage.id))
                .limit(30)
                .all()
            )
            messages.reverse()  # Oldest at top, newest at bottom

            chat_container = st.container(height=420)
            with chat_container:
                if not messages:
                    st.info(f"No messages in **{channel}** yet. Start the conversation!")
                for m in messages:
                    time_str = m.created_at.strftime("%d %b • %I:%M %p")
                    role_badge = f"badge-{m.user.role.lower()}"
                    is_friendly = bool(m.room_code)
                    box_class = "chat-friendly" if is_friendly else "chat-msg"
                    room_banner = (
                        f"<div style='margin-top:6px; color:#10B981; font-weight:800;'>"
                        f"🎮 {m.mode_tag or 'Friendly'} Match Room ID: <code>{m.room_code}</code></div>"
                        if is_friendly
                        else ""
                    )
                    st.markdown(
                        f"""
                        <div class="{box_class}">
                            <div style="display:flex; justify-content:space-between; font-size:0.85rem;">
                                <span><b>{m.user.in_game_name}</b> <span class="{role_badge}">{m.user.role}</span></span>
                                <span style="color:#94A3B8;">{time_str}</span>
                            </div>
                            <div style="margin-top:5px; color:#F1F5F9;">{m.message}</div>
                            {room_banner}
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )

            if user:
                with st.form("send_chat_form", clear_on_submit=True):
                    msg_text = st.text_input("Type a message to the community...")
                    send_btn = st.form_submit_button("Send Message 📨", use_container_width=True)
                    if send_btn and msg_text.strip():
                        db.add(
                            ChatMessage(
                                user_id=user["id"],
                                channel=channel,
                                message=msg_text.strip(),
                            )
                        )
                        db.commit()
                        st.rerun()
            else:
                st.info("Sign in via **Register and Login** to send messages.")

    # Right: Quick Friendly Match Room Post
    with col_friendly:
        st.subheader("🎮 Post a Friendly Match Room")
        st.caption("Hosting a quick friendly or 3v3/5v5 practice room? Post your Room ID so players can join right away!")

        if not user:
            st.warning("Sign in to post a Friendly Match Room.")
        else:
            with st.form("friendly_room_form", clear_on_submit=True):
                mode_tag = st.selectbox(
                    "Match Mode",
                    ["1v1", "2v2", "3v3", "4v4", "5v5", "6v6", "7v7", "8v8", "9v9", "10v10"],
                )
                room_code = st.text_input("eFootball Match Room ID / Password* (e.g., Room: 0482-9104 | Pass: 12)").strip()
                note = st.text_input("Match Note (e.g., 'Golden Goal / Practice for Weekend Cup')").strip()
                post_room_btn = st.form_submit_button("📢 Broadcast Match Room", use_container_width=True)

                if post_room_btn:
                    if not room_code:
                        st.error("Please enter your eFootball Match Room ID.")
                    else:
                        db.add(
                            ChatMessage(
                                user_id=user["id"],
                                channel="Friendly Matchmaking",
                                message=note or f"{user['in_game_name']} is looking for a {mode_tag} friendly match!",
                                room_code=room_code,
                                mode_tag=mode_tag,
                            )
                        )
                        db.commit()
                        st.success("Match Room broadcasted to **Friendly Matchmaking**!")
                        st.rerun()
finally:
    db.close()
