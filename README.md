# RAG Document Assistant | Document Q&A

A **self-directed project** exploring Retrieval-Augmented Generation (RAG): upload PDF documents and ask questions about them, with answers streamed back together with the source passages they are based on.

## Features

- **FastAPI PDF ingestion with background indexing** — uploads return quickly while parsing and vector indexing run as background tasks.
- **LlamaIndex** for document loading, chunking, and retrieval orchestration.
- **ChromaDB session-isolated vector collections** — each session gets its own collection, so one user's documents are not mixed with another's.
- **Ollama Llama 3** as the local LLM for answer generation.
- **Nomic embeddings** (`nomic-embed-text`) for semantic search over document chunks.
- **SSE-streamed answers** (Server-Sent Events) with **source snippets and similarity scores**, so every answer can be traced back to the document.
- **Pydantic structured JSON** output, enforcing a consistent response schema for summaries, answers, and references.
- **Bilingual Streamlit UI** (English / Traditional Chinese).
- **Docker Compose** setup for running the frontend, backend, and Ollama together.

## Architecture

```text
Streamlit UI  --HTTP/SSE-->  FastAPI backend  --REST-->  Ollama (Llama 3)
                                  |
                                  +--> LlamaIndex --> ChromaDB (session-isolated collections)
                                  +--> Nomic embeddings
```

## Tech Stack

- Python, FastAPI
- LlamaIndex, ChromaDB
- Ollama (Llama 3), Nomic embeddings
- Pydantic, Server-Sent Events (SSE)
- Streamlit
- Docker / Docker Compose

## Running Locally

```bash
docker compose up --build
```

Then open the Streamlit UI, upload a PDF, wait for indexing to finish, and start asking questions.
