import json
import os
import streamlit as st
from streamlit_cookies_manager import EncryptedCookieManager
import uuid

from utils.security import encrypt_key, decrypt_key

SESSION_DIR = "sessions"
os.makedirs(SESSION_DIR, exist_ok=True)

def initialize_cookies():
    cookie_password = os.getenv("COOKIE_SECRET")

    if not cookie_password:
        st.error("COOKIE_SECRET is not set. Add it to your environment or .env file.")
        st.stop()

    cookies = EncryptedCookieManager(prefix="docuchat_", password=cookie_password)
    if not cookies.ready():
        st.stop()

    if "session_id" not in cookies:
        cookies["session_id"] = str(uuid.uuid4())
        cookies.save()

    st.session_state.session_id = cookies["session_id"]

def get_session_file():
    session_id = st.session_state.get("session_id")

    if not session_id:
        return None

    return os.path.join(
        SESSION_DIR,
        f"session_{session_id}.json"
    )

def save_session():
    session_file = get_session_file()

    if not session_file:
        return

    api_key = st.session_state.get("api_key")
    encrypted_key = encrypt_key(api_key) if api_key else None
    data = {
        "api_key": encrypted_key,
        "key_valid": st.session_state.get("key_valid"),
        "chats": st.session_state.get("chats"),
        "chat_order": st.session_state.get("chat_order"),
        "current_chat": st.session_state.get("current_chat"),
    }

    with open(session_file, "w") as f:
        json.dump(data, f)


def load_session():
    session_file = get_session_file()

    if not session_file or not os.path.exists(session_file):
        return

    with open(session_file, "r") as f:
        data = json.load(f)

    encrypted_key = data.get("api_key")

    if encrypted_key:
        st.session_state.api_key = decrypt_key(encrypted_key)
        st.session_state.key_valid = True
    else:
        st.session_state.key_valid = False

    st.session_state.chats = data.get("chats", {})
    st.session_state.chat_order = data.get("chat_order", [])
    st.session_state.current_chat = data.get("current_chat")

    old_active_files = data.get("active_files", [])
    old_file_hashes = data.get("active_file_hashes", {})

    if old_active_files and st.session_state.current_chat in st.session_state.chats:
        chat = st.session_state.chats[st.session_state.current_chat]
        chat.setdefault("documents", {})

        if not chat["documents"]:
            for filename in old_active_files:
                chat["documents"][filename] = old_file_hashes.get(filename, "")
