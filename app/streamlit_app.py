"""
PersonaMood-AI Streamlit Frontend
Single Deployment Version
"""

import os
import sys
import uuid
from pathlib import Path

import requests
import streamlit as st


def get_session_id_from_query_params():
    session_id = st.query_params.get("session_id")

    if isinstance(session_id, list):
        session_id = session_id[0] if session_id else None

    return session_id


def user_friendly_error_message(error):
    return (
        "I’m sorry, I couldn’t generate a response right now. "
        "Please try again in a moment."
    )


def get_backend_health_status():
    api_url = os.getenv("PERSONAMOOD_API_URL")

    if not api_url:
        return None

    try:
        response = requests.get(
            f"{api_url.rstrip('/')}/health",
            timeout=2
        )

        response.raise_for_status()

        return response.json()

    except Exception as exc:
        return {
            "status": "unavailable",
            "error": str(exc)
        }


def clear_backend_session(session_id):
    api_url = os.getenv("PERSONAMOOD_API_URL")

    if not api_url or not session_id:
        return

    try:
        requests.post(
            f"{api_url.rstrip('/')}/clear",
            json={"session_id": session_id},
            timeout=2,
        )
    except Exception:
        return


# ----------------------------------------------------
# Import chatbot
# ----------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SRC_PATH = PROJECT_ROOT / "src"

if str(SRC_PATH) not in sys.path:
    sys.path.append(str(SRC_PATH))

from chatbot import PersonaMoodChatbot

# ----------------------------------------------------
# Streamlit Config
# ----------------------------------------------------

st.set_page_config(
    page_title="PersonaMood-AI",
    page_icon="🧠",
    layout="wide"
)

# ----------------------------------------------------
# Session State
# ----------------------------------------------------

session_id_from_url = get_session_id_from_query_params()

if session_id_from_url:
    st.session_state.session_id = session_id_from_url
    st.session_state.session_restored = True
else:
    st.session_state.session_id = uuid.uuid4().hex
    st.query_params["session_id"] = st.session_state.session_id
    st.session_state.session_restored = False

if "bot" not in st.session_state:
    try:
        st.session_state.bot = PersonaMoodChatbot(
            session_id=st.session_state.session_id
        )
        st.session_state.chatbot_status = "ready"
        st.session_state.chatbot_error = None
    except Exception as e:
        st.session_state.bot = None
        st.session_state.chatbot_status = "unavailable"
        st.session_state.chatbot_error = str(e)

if "messages" not in st.session_state:
    st.session_state.messages = []

if "backend_status" not in st.session_state:
    st.session_state.backend_status = get_backend_health_status()

# ----------------------------------------------------
# Sidebar
# ----------------------------------------------------

with st.sidebar:

    st.title("🧠 PersonaMood-AI")

    st.markdown("""
### AI Features

- Personality Detection
- Mood Detection
- Prompt Engineering
- GPT Response Generation
""")

    developer_mode = st.toggle(
        "Developer Mode",
        value=False
    )

    st.text_input(
        "Session ID",
        value=st.session_state.session_id,
        disabled=True,
        key="session_id_display"
    )

    if st.session_state.session_restored:
        st.info("♻️ Restored saved session from browser refresh")
    else:
        st.info("🆕 New session started")

    if st.button("🔄 New Session"):
        clear_backend_session(st.session_state.session_id)
        st.session_state.session_id = uuid.uuid4().hex
        st.query_params["session_id"] = st.session_state.session_id
        st.session_state.session_restored = False
        st.session_state.bot = PersonaMoodChatbot(
            session_id=st.session_state.session_id
        )
        st.session_state.messages = []
        st.session_state.chatbot_status = "ready"
        st.session_state.chatbot_error = None
        st.rerun()

    if st.session_state.chatbot_status == "ready":
        st.success("🟢 Chatbot Ready")
    else:
        st.warning("⚠️ Chatbot Unavailable")

        if developer_mode and st.session_state.chatbot_error:
            st.code(st.session_state.chatbot_error)

    if st.session_state.backend_status:
        backend_status = st.session_state.backend_status
        bot_ready = backend_status.get("bot_ready", False)
        session_store_ready = backend_status.get("session_store_ready", False)

        if (
            backend_status.get("status") == "healthy"
            and bot_ready
            and session_store_ready
        ):
            st.info("🌐 API Health: Ready")
        elif backend_status.get("status") == "unavailable":
            st.warning("🌐 API Health: Unavailable")
        else:
            st.warning("🌐 API Health: Degraded")

        if developer_mode:
            st.caption("Ready State")
            st.json(
                {
                    "bot_ready": bot_ready,
                    "session_store_ready": session_store_ready,
                    "status": backend_status.get("status")
                }
            )

            if backend_status.get("bot_error"):
                st.code(backend_status["bot_error"])
            if backend_status.get("session_store_error"):
                st.code(backend_status["session_store_error"])

    if st.button("🗑 Clear Conversation"):

        clear_backend_session(st.session_state.session_id)

        if st.session_state.bot is not None:
            st.session_state.bot.clear_memory()

        st.session_state.messages = []

        st.rerun()

# ----------------------------------------------------
# Main Page
# ----------------------------------------------------

st.title("🧠 PersonaMood-AI")

st.caption(
    "Adaptive AI Chatbot powered by Personality & Mood Detection"
)

# ----------------------------------------------------
# Previous Messages
# ----------------------------------------------------

for msg in st.session_state.messages:

    with st.chat_message(msg["role"]):

        st.markdown(msg["content"])

        if (
            developer_mode
            and msg["role"] == "assistant"
            and "debug" in msg
        ):

            with st.expander("Developer Insights"):

                st.write("Detected Mood")

                st.success(msg["debug"]["mood"])

                st.write("Detected Personality")

                st.json(msg["debug"]["personality"])

# ----------------------------------------------------
# Chat Input
# ----------------------------------------------------

if st.session_state.chatbot_status != "ready":
    st.info("The chatbot is currently unavailable. Please check the backend environment or model setup.")

prompt = st.chat_input("Type your message...")

if prompt is not None and st.session_state.chatbot_status == "ready":

    prompt = prompt.strip()

    if not prompt:

        st.warning("Please enter a message before sending.")

    else:

        st.session_state.messages.append(
            {
                "role": "user",
                "content": prompt
            }
        )

        with st.chat_message("user"):
            st.markdown(prompt)

        with st.spinner("Thinking..."):

            try:

                result = st.session_state.bot.chat(prompt)

                assistant = result["response"]

                mood = result["mood"]

                personality = result["personality"]

                debug_error = None

            except Exception as e:

                assistant = user_friendly_error_message(e)

                mood = "unknown"

                personality = {}

                debug_error = str(e)

        with st.chat_message("assistant"):

            st.markdown(assistant)

            if developer_mode:

                with st.expander("Developer Insights"):

                    st.write("Detected Mood")

                    st.success(mood)

                    st.write("Detected Personality")

                    st.json(personality)

                    if debug_error:

                        st.write("Error Details")

                        st.code(debug_error)

        st.session_state.messages.append(
            {
                "role": "assistant",
                "content": assistant,
                "debug": {
                    "mood": mood,
                    "personality": personality,
                    "error": debug_error
                }
            }
        )

# ----------------------------------------------------
# Download Conversation
# ----------------------------------------------------

st.divider()

conversation = ""

for msg in st.session_state.messages:

    conversation += (
        f"{msg['role'].upper()}:\n"
        f"{msg['content']}\n\n"
    )

st.download_button(
    "📥 Download Conversation",
    conversation,
    file_name="conversation.txt",
    mime="text/plain"
)