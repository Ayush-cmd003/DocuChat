import streamlit as st
import uuid
from prompts.welcome_prompt import WELCOME_MESSAGE


def initialize_session():

    if "key_valid" not in st.session_state:
        st.session_state.key_valid = False

    if "api_key" not in st.session_state:
        st.session_state.api_key = None

    if "chats" not in st.session_state:
        st.session_state.chats = {}

    if "chat_order" not in st.session_state:
        st.session_state.chat_order = []

    if "current_chat" not in st.session_state:
        st.session_state.current_chat = None


def create_new_chat():

    chat_id = f"chat_{uuid.uuid4().hex[:8]}"

    messages = []

    if st.session_state.get("key_valid", False):
        messages.append(("assistant", WELCOME_MESSAGE))

    st.session_state.chats[chat_id] = {
        "messages": messages,
        "title": "New Chat",
        "documents": {},
    }

    st.session_state.chat_order.insert(0, chat_id)
    st.session_state.current_chat = chat_id


def delete_current_chat():
    current = st.session_state.current_chat

    if current in st.session_state.chat_order:
        st.session_state.chat_order.remove(current)

    st.session_state.chats.pop(current, None)

    if st.session_state.chat_order:
        st.session_state.current_chat = st.session_state.chat_order[0]
    else:
        create_new_chat()


def update_chat_title(chat, question: str, max_length: int = 50):
    if chat["title"] != "New Chat":
        return

    title = question.strip()

    if len(title) > max_length:
        title = title[:max_length].rsplit(" ", 1)[0] + "..."

    chat["title"] = title


def ensure_chat_document_state(chat):
    if "documents" not in chat:
        chat["documents"] = {}

    return chat["documents"]
