🏢 Enterprise RAG Assistant

An enterprise-grade Retrieval-Augmented Generation (RAG) system built with FastAPI, Streamlit, LlamaIndex, ChromaDB, and Ollama (Llama 3), featuring structured data output via Pydantic Guardrails and automated PDF/OCR preprocessing.

🌟 Key Features

Automated File Parsing & Encoding Fix: Integrates PyMuPDF (fitz) to extract text and convert PDFs directly into clean Markdown (.md) files upon upload, preventing character encoding issues and corrupted text.

Asynchronous Background Processing: Document ingestion and vector index generation are executed asynchronously via BackgroundTasks to prevent API timeouts and eliminate unwanted Uvicorn hot-reload loops.

Structured Guardrail Responses: Leverages PydanticOutputParser to enforce strict JSON schemas for LLM outputs (including summaries, detailed answers, key terms, and confidence levels).

Source Attribution & Scoring: Streams response tokens smoothly while embedding granular reference source metadata and vector similarity scores.

Session Isolation & i18n Support: Supports session_id isolation for independent user data environments alongside multi-language (Chinese/English) capabilities.

Full Containerization: Fully orchestrated using Docker Compose with persistent data directories isolated outside the /app codebase.

🏗️ Architecture

```text
+-------------------+           +-------------------+           +-------------------+
|                   |  HTTP     |                   |  HTTP/    |                   |
| Streamlit UI      | --------> | FastAPI Backend   | --------> | Ollama (Llama 3)  |
| (Frontend Port    |           | (Backend Port     |  REST     | (Port 11434)      |
|  8501)            |           |  8000)            |           |                   |
+-------------------+           +-------------------+           +-------------------+
                                          |
                                          | Local Vector I/O
                                          v
                                +-------------------+
                                | ChromaDB Engine   |
                                | (Persistent Disk) |
                                +-------------------+

```
📂 Project Structure
```
enterprise-rag-assistant/
├── backend/
│   ├── main.py                # FastAPI endpoints and background tasks
│   ├── rag_engine.py          # LlamaIndex core pipeline and PDF transformation
│   ├── schemas.py             # Pydantic structured output models
│   └── evaluate_rag.py        # RAG evaluation script
├── frontend/
│   ├── app.py                 # Streamlit UI interface & streaming response handler
│   └── i18n.py                # Frontend internationalization settings
├── .gitignore                 # Git ignore configuration
├── Dockerfile                 # Backend container configuration
├── docker-compose.yml         # Multi-container service configuration
├── requirements.txt           # Python dependencies
└── README.md                  # Project documentation
```

🚀 Quick Start

1. Prerequisites

Docker installed and running.

Ollama running on your host machine or network with the necessary models pulled:

ollama pull llama3
ollama pull nomic-embed-text


2. Clone the Repository

git clone https://github.com/WONG-HoYin/Enterprise-Rag-Assistant.git
cd Enterprise-Rag-Assistant


3. Launch with Docker Compose

docker compose up --build -d


Once running, access the following services:

Streamlit UI: http://localhost:8501

FastAPI Interactive Docs: http://localhost:8000/docs

🛠️ API Reference

1. Upload Document POST /api/upload

Form Data:

file: Target document (.pdf, .md, .txt)

session_id: (Optional) Session identifier, defaults to "default"

Response:

{
  "filename": "document.pdf",
  "status": "Upload accepted. Processing PDF/OCR and indexing in background."
}


2. Knowledge Base Query POST /api/query (Streaming Event Stream)

Request Body:

{
  "question": "What is the primary objective of this project?",
  "session_id": "default",
  "lang": "en"
}


Response: Server-Sent Events (SSE) stream ending with a source reference tag (__SOURCE_REF:).

🔒 Data Persistence

To prevent Uvicorn from auto-reloading when new documents or database files are written, data paths are mapped outside /app:

/data: Contains raw and processed Markdown files.

/chroma_db: Stores persistent ChromaDB vector collections.

📄 License

This project is licensed under the MIT License.
