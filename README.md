# Nexus — Agentic RAG Assistant

Nexus is an AI assistant that enables users to upload knowledge documents and interact with an AI agent capable of retrieval-augmented generation (RAG), math calculations, and order lookups.

## Architecture

* **Frontend**: React, Vite, TypeScript, Tailwind CSS
* **Backend**: FastAPI, Python 3.12+
* **Orchestration**: LangGraph, LangChain
* **LLM Provider**: Google Gemini API
* **Vector Store**: ChromaDB

## Quick Start (Development)

### Backend Setup
```bash
cd backend
python -m venv .venv
# On Windows PowerShell:
.venv\Scripts\Activate.ps1
# On Linux/macOS:
source .venv/bin/activate

pip install -r requirements.txt
cp ../.env.example .env
# Set GEMINI_API_KEY in .env

uvicorn app.main:app --reload --port 8000
```

### Frontend Setup
```bash
cd frontend
npm install
npm run dev
```

## Running Tests
```bash
cd backend
pytest
```
