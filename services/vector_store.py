import os

os.environ.setdefault("PROTOCOL_BUFFERS_PYTHON_IMPLEMENTATION", "python")

import streamlit as st
import shutil
import uuid

from langchain_community.vectorstores import Chroma
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

from config.settings import CHUNK_SIZE, CHUNK_OVERLAP


@st.cache_resource(show_spinner=False)
def load_vector_store(_embeddings, persist_dir):
    os.makedirs(persist_dir, exist_ok=True)

    try:
        return Chroma(
            persist_directory=persist_dir,
            embedding_function=_embeddings
        )

    except Exception:
        shutil.rmtree(persist_dir, ignore_errors=True)
        return None


def add_documents(vector_store, embeddings, text, filename, persist_dir):

    docs = [Document(page_content=text.lower(), metadata={"source": filename})]

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP
    )

    chunks = splitter.split_documents(docs)

    ids = []
    unique_chunks = []

    # Generate truly unique IDs
    for chunk in chunks:
        chunk_id = str(uuid.uuid4())
        ids.append(chunk_id)
        unique_chunks.append(chunk)

    # Create DB if it doesn't exist
    if vector_store is None:

        db = Chroma.from_documents(
            unique_chunks,
            embeddings,
            ids=ids,
            persist_directory=persist_dir
        )

        db.persist()
        return db

    # Add to existing DB
    vector_store.add_documents(unique_chunks, ids=ids)
    vector_store.persist()

    return vector_store


def remove_documents_by_source(vector_store, source: str):
    if vector_store is None:
        return vector_store

    collection = vector_store._collection
    ids = collection.get(where={"source": source})["ids"]

    if ids:
        collection.delete(ids=ids)
        vector_store.persist()

    return vector_store
