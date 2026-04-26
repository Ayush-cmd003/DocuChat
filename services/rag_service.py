from prompts.system_prompt import SYSTEM_PROMPT


GREETING_RESPONSE = "Hello! How can I help you with your documents today?"
NO_DOCUMENTS_RESPONSE = "No documents are currently uploaded."
NOT_FOUND_RESPONSE = "The answer was not found in the uploaded documents."


def is_greeting(question: str) -> bool:
    return question.lower().strip() in {"hello", "hi", "hey"}


def build_conversation_history(messages: list[tuple], exclude_latest: bool = True) -> str:
    history_messages = messages[:-1] if exclude_latest else messages
    lines = []

    for message in history_messages:
        role, content = message[0], message[1]
        speaker = "User" if role == "user" else "Assistant"
        lines.append(f"{speaker}: {content}")

    return "\n".join(lines)


def get_relevant_documents(vector_store, question: str, top_k: int):
    if vector_store is None:
        return []

    return vector_store.similarity_search(question.lower(), k=top_k)


def get_sources(documents) -> list[str]:
    sources = {
        doc.metadata.get("source")
        for doc in documents
        if doc.metadata.get("source")
    }
    return sorted(sources)


def build_document_prompt(question: str, documents, messages: list[tuple]) -> str:
    context = "\n\n".join(doc.page_content for doc in documents)
    history = build_conversation_history(messages)

    return (
        SYSTEM_PROMPT.format(context=context)
        + "\n\nConversation History:\n"
        + history
        + f"\nUser Question: {question}"
    )


def stream_visible_response(llm, prompt: str):
    thinking = False

    for chunk in llm.stream(prompt):
        token = getattr(chunk, "content", "") or ""

        if "<think>" in token:
            thinking = True
            token = token.split("<think>")[0]

        if "</think>" in token:
            thinking = False
            token = token.split("</think>")[-1]

        if thinking or not token:
            continue

        yield token
