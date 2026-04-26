# DocuChat

An AI-powered document question-answering system built with **Streamlit, LangChain, ChromaDB, and Groq LLM**.

DocuChat lets users upload PDF or DOCX documents and ask questions about them using Retrieval-Augmented Generation (RAG).

## Features

- Upload PDF or DOCX documents
- AI-powered document Q&A
- Multi-chat support
- Vector search using ChromaDB
- Streaming responses
- Groq-powered LLM inference
- Per-session vector database storage

## Architecture

```text
Streamlit UI
  -> Document Upload
  -> Text Extraction
  -> Chunking
  -> Embeddings (BGE)
  -> Chroma Vector DB
  -> Similarity Search
  -> Groq LLM
  -> Streaming Answer
```

## Installation

1. Install dependencies:

```bash
pip install -r requirements.txt
```

2. Add required environment variables to `.env`:

```bash
COOKIE_SECRET=your-cookie-secret
FERNET_SECRET_KEY=your-fernet-key
```

Generate a Fernet key with:

```bash
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

3. Run the application:

```bash
streamlit run app.py
```

## API Key Setup

1. Sign up at https://console.groq.com if you do not already have an account.
2. Go to API Keys.
3. Select **Create API Key**.
4. Name it, for example `DocuChat Integration`, and submit.
5. Copy the key. It will only be shown once.

## Project Structure

```text
DocuChat/
├── app.py
├── requirements.txt
├── README.md
├── assets/
├── config/
├── prompts/
├── services/
├── styles/
└── utils/
```

Runtime session files are created in `sessions/`. Vector database files are stored under the path configured by `VECTOR_DB_PATH` in `config/settings.py`.

## Technologies Used

- Streamlit
- LangChain
- ChromaDB
- HuggingFace Embeddings
- Groq LLM

## License

MIT License
