import os

import streamlit as st
from dotenv import load_dotenv
from langchain_groq import ChatGroq

from config.settings import MAX_FILE_SIZE_MB, MODEL_NAME, TOP_K, VECTOR_DB_PATH
from prompts.instructions_prompt import SETUP_INSTRUCTIONS
from prompts.welcome_prompt import WELCOME_MESSAGE
from services.document_loader import extract_text
from services.embeddings import load_embeddings
from services.llm_service import create_llm
from services.rag_service import (
    GREETING_RESPONSE,
    NO_DOCUMENTS_RESPONSE,
    NOT_FOUND_RESPONSE,
    build_document_prompt,
    get_relevant_documents,
    get_sources,
    is_greeting,
    stream_visible_response,
)
from services.vector_store import (
    add_documents,
    load_vector_store,
    remove_documents_by_source,
)
from utils.chat_manager import (
    create_new_chat,
    delete_current_chat,
    ensure_chat_document_state,
    initialize_session,
    update_chat_title,
)
from utils.file_utils import get_file_hash, get_file_size_mb
from utils.session_data import (
    get_session_file,
    initialize_cookies,
    load_session,
    save_session,
)
from utils.style_loader import load_css
from utils.ui_components import render_copy_bar


load_dotenv()


def validate_environment() -> None:
    if not os.getenv("FERNET_SECRET_KEY"):
        st.error("FERNET_SECRET_KEY is not set. Add it to your environment or .env file.")
        st.stop()


def setup_page() -> None:
    st.set_page_config(
        page_title="DocuChat",
        page_icon="assets/favicon.ico",
        layout="wide",
    )
    load_css("styles/main.css")
    st.markdown("<h1 style='margin-bottom:0;'>DocuChat</h1>", unsafe_allow_html=True)
    st.markdown(
        "<p style='color:gray;margin-top:0;'>Ask questions about your documents using AI</p>",
        unsafe_allow_html=True,
    )
    st.divider()


def setup_session() -> None:
    initialize_cookies()

    if "session_loaded" not in st.session_state:
        load_session()
        st.session_state.session_loaded = True

    initialize_session()

    if not st.session_state.chats:
        create_new_chat()

    if st.session_state.current_chat not in st.session_state.chats:
        create_new_chat()

    chat = st.session_state.chats[st.session_state.current_chat]
    ensure_chat_document_state(chat)

    st.session_state.vector_path = get_current_chat_vector_path()
    os.makedirs(st.session_state.vector_path, exist_ok=True)


def get_current_chat_vector_path() -> str:
    return os.path.join(
        VECTOR_DB_PATH,
        f"session_{st.session_state.session_id}",
        st.session_state.current_chat,
    )


def get_active_documents() -> dict[str, str]:
    chat = st.session_state.chats[st.session_state.current_chat]
    return ensure_chat_document_state(chat)


def load_rag_resources():
    with st.spinner("Loading embedding model..."):
        embeddings = load_embeddings()

    current_chat = st.session_state.current_chat
    needs_reload = (
        st.session_state.get("vector_store") is None
        or st.session_state.get("vector_store_chat_id") != current_chat
    )

    if needs_reload:
        with st.spinner("Loading document database..."):
            st.session_state.vector_store = load_vector_store(
                embeddings,
                st.session_state.vector_path,
            )
            st.session_state.vector_store_chat_id = current_chat

    return embeddings


def remove_uploaded_file(filename: str, embeddings) -> None:
    documents = get_active_documents()
    documents.pop(filename, None)
    st.session_state.vector_store = remove_documents_by_source(
        st.session_state.vector_store,
        filename,
    )
    st.session_state.vector_store = load_vector_store(
        embeddings,
        st.session_state.vector_path,
    )
    st.session_state.vector_store_chat_id = st.session_state.current_chat
    save_session()


def handle_uploaded_files(files, embeddings) -> None:
    if not files or not st.session_state.key_valid:
        return

    for file in files:
        if get_file_size_mb(file) > MAX_FILE_SIZE_MB:
            st.toast(f"{file.name} exceeds the {MAX_FILE_SIZE_MB}MB limit.")
            continue

        file_hash = get_file_hash(file)
        documents = get_active_documents()

        is_duplicate_name = file.name in documents
        is_duplicate_hash = file_hash in documents.values()

        if is_duplicate_name or is_duplicate_hash:
            st.toast(f"{file.name} is already uploaded.")
            continue

        text = extract_text(file)

        if not text.strip():
            st.toast(f"{file.name} has no extractable text.")
            continue

        st.session_state.vector_store = add_documents(
            st.session_state.vector_store,
            embeddings,
            text,
            file.name,
            st.session_state.vector_path,
        )
        documents[file.name] = file_hash
        save_session()


def render_sidebar(embeddings) -> None:
    with st.sidebar:
        st.markdown("## Documents")

        disable_buttons = not st.session_state.key_valid
        files = st.file_uploader(
            "Upload PDF or DOCX",
            type=["pdf", "docx"],
            accept_multiple_files=True,
            disabled=disable_buttons,
        )

        handle_uploaded_files(files, embeddings)

        documents = get_active_documents()

        if documents:
            st.markdown("### Uploaded")

            for filename in sorted(documents):
                name_col, remove_col = st.columns([0.82, 0.18])

                with name_col:
                    st.caption(filename)

                with remove_col:
                    if st.button(
                        "",
                        key=f"remove_{filename}",
                        icon=":material/close:",
                        help=f"Remove {filename}",
                    ):
                        remove_uploaded_file(filename, embeddings)
                        st.rerun()

        st.divider()
        st.markdown("## Chats")

        if st.button("New Chat", use_container_width=True, disabled=disable_buttons):
            create_new_chat()
            save_session()
            st.rerun()

        st.markdown("---")
        st.session_state.chat_order = list(dict.fromkeys(st.session_state.chat_order))

        for chat_id in st.session_state.chat_order:
            chat_item = st.session_state.chats[chat_id]
            label = chat_item["title"]

            if chat_id == st.session_state.current_chat:
                label = f"> {label}"

            if st.button(label, key=f"chat_{chat_id}", use_container_width=True, disabled=disable_buttons):
                st.session_state.current_chat = chat_id
                st.session_state.vector_store = None
                st.session_state.vector_store_chat_id = None
                save_session()
                st.rerun()


def render_chat_header(chat) -> None:
    if not st.session_state.key_valid:
        return

    header_col, delete_col, logout_col = st.columns([0.90, 0.05, 0.05])

    with header_col:
        st.subheader(chat["title"])

    with delete_col:
        if st.button("", icon=":material/delete:", help="Delete Chat"):
            delete_current_chat()
            st.session_state.vector_store = None
            st.session_state.vector_store_chat_id = None
            st.session_state.vector_path = get_current_chat_vector_path()
            save_session()
            st.rerun()

    with logout_col:
        if st.button("", icon=":material/logout:", help="Use New API Key"):
            session_file = get_session_file()

            if session_file and os.path.exists(session_file):
                os.remove(session_file)

            st.session_state.api_key = None
            st.session_state.key_valid = False
            st.session_state.vector_store = None
            st.session_state.vector_store_chat_id = None
            st.rerun()

    st.divider()


def render_api_key_screen() -> None:
    if st.session_state.key_valid:
        return

    st.info("### Setup Required")
    st.markdown(f'<div class="setup-card">{SETUP_INSTRUCTIONS}</div>', unsafe_allow_html=True)
    st.markdown(
        """
        <div class="api-card">
            <h3>Enter your Groq API Key</h3>
            <p>Your API key is only used to connect DocuChat with Groq.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    with st.form("api_key_form"):
        key = st.text_input(
            "Groq API Key",
            type="password",
            placeholder="gsk_...",
            label_visibility="collapsed",
        )
        verify = st.form_submit_button("Verify Key", use_container_width=True)

        if verify:
            if not key:
                st.error("Please enter your API key.")
            else:
                try:
                    test_llm = ChatGroq(
                        model=MODEL_NAME,
                        groq_api_key=key,
                        reasoning_format="hidden",
                    )
                    test_llm.invoke("hello")

                    st.session_state.api_key = key
                    st.session_state.key_valid = True

                    if not st.session_state.chats:
                        create_new_chat()
                    else:
                        chat = st.session_state.chats[st.session_state.current_chat]
                        if not chat["messages"]:
                            chat["messages"].append(("assistant", WELCOME_MESSAGE))

                    save_session()
                    st.success("API key verified successfully.")
                    st.rerun()
                except Exception:
                    st.error("Invalid Groq API key.")

    st.stop()


def render_chat_history(messages) -> None:
    for message in messages:
        role, content = message[0], message[1]
        sources = message[2] if len(message) > 2 else None

        with st.chat_message(role):
            st.markdown(content)

            if role == "assistant" and sources:
                render_copy_bar(content, sources)


def append_assistant_message(messages, response: str, sources: list[str] | None = None) -> None:
    with st.chat_message("assistant"):
        st.markdown(response)
        if sources:
            render_copy_bar(response, sources)

    if sources:
        messages.append(("assistant", response, sources))
    else:
        messages.append(("assistant", response))

    save_session()


def answer_question(question: str, chat, messages, llm) -> None:
    with st.chat_message("user"):
        st.markdown(question)

    messages.append(("user", question))
    update_chat_title(chat, question)
    save_session()

    if is_greeting(question):
        append_assistant_message(messages, GREETING_RESPONSE)
        return

    if not get_active_documents():
        append_assistant_message(messages, NO_DOCUMENTS_RESPONSE)
        return

    relevant_docs = get_relevant_documents(st.session_state.vector_store, question, TOP_K)

    if not relevant_docs:
        append_assistant_message(messages, NOT_FOUND_RESPONSE)
        return

    sources = get_sources(relevant_docs)
    prompt = build_document_prompt(question, relevant_docs, messages)

    with st.chat_message("assistant"):
        with st.spinner("Analyzing your documents..."):
            response_container = st.empty()
            full_response = ""

            for token in stream_visible_response(llm, prompt):
                full_response += token
                response_container.markdown(full_response)

            response_container.markdown(full_response)
            render_copy_bar(full_response, sources)

    messages.append(("assistant", full_response, sources))
    save_session()


def main() -> None:
    setup_page()
    validate_environment()
    setup_session()

    embeddings = load_rag_resources()
    render_sidebar(embeddings)

    chat = st.session_state.chats[st.session_state.current_chat]
    messages = chat["messages"]

    render_chat_header(chat)
    render_api_key_screen()
    render_chat_history(messages)

    llm = create_llm(st.session_state.api_key) if st.session_state.api_key else None
    question = st.chat_input("Ask something...")

    if question and llm:
        try:
            answer_question(question.strip(), chat, messages, llm)
        except Exception as exc:
            st.error(f"Error generating answer: {exc}")


if __name__ == "__main__":
    main()
