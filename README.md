# Nexus — Autonomous Agentic RAG Assistant

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue.svg?logo=python&logoColor=white)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.110%2B-009688.svg?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![LangGraph](https://img.shields.io/badge/LangGraph-StateGraph-FF6F00.svg?logo=langchain&logoColor=white)](https://langchain-ai.github.io/langgraph/)
[![Google Gemini](https://img.shields.io/badge/Google%20Gemini-text--embedding--004-4285F4.svg?logo=google&logoColor=white)](https://ai.google.dev/)
[![ChromaDB](https://img.shields.io/badge/Vector%20DB-ChromaDB-orange.svg)](https://trychroma.com)
[![React](https://img.shields.io/badge/Frontend-React%2018%20%2B%20TypeScript-61DAFB.svg?logo=react&logoColor=black)](https://react.dev)
[![TailwindCSS](https://img.shields.io/badge/UI-TailwindCSS%203-38B2AC.svg?logo=tailwindcss&logoColor=white)](https://tailwindcss.com)
[![Tests](https://img.shields.io/badge/Tests-44%20Passed-brightgreen.svg?logo=pytest&logoColor=white)](https://docs.pytest.org)

**Nexus** is an enterprise-grade, production-ready AI Assistant designed for intelligent e-commerce customer support, policy discovery, and order management. It couples a **Retrieval-Augmented Generation (RAG)** pipeline over persistent vector embeddings with a **LangGraph StateGraph Agent** capable of autonomous decision-making and multi-step tool execution.

---

## 🏗️ System Architecture

```mermaid
flowchart TD
    UserReq["User Prompt / Query"] --> AgentNode["LangGraph Agent Node\n(StateGraph with MessagesState)"]
    AgentNode --> Decision{"Tool Call\nRequired?"}
    
    Decision -->|"document_search"| ToolDoc["Document Search Tool\n(ChromaDB RAG Retrieval)"]
    Decision -->|"calculator"| ToolCalc["Calculator Tool\n(Safe AST Math Evaluation)"]
    Decision -->|"order_lookup"| ToolOrder["Order Lookup Tool\n(E-Commerce Order Tracker)"]
    Decision -->|"None / Direct"| FinalAnswer["Final Grounded Response"]
    
    ToolDoc --> ToolNode["Tool Execution Node"]
    ToolCalc --> ToolNode
    ToolOrder --> ToolNode
    
    ToolNode --> AgentNode
    
    subgraph Knowledge Base Ingestion
        DocInput["PDF / MD / TXT Docs"] --> Splitter["Recursive Character Splitter"]
        Splitter --> Embedder["Gemini Embeddings\n(models/text-embedding-004)"]
        Embedder --> VectorDB[("ChromaDB Vector Store\n(nexus_knowledge)")]
    end
    
    VectorDB -.-> ToolDoc
```

---

## ✨ Key Architectural Capabilities

### 1. Document Ingestion & Vector Storage (Phases 1–2)
- **Multi-Format Ingestion**: Native extraction and structural parsing for `.pdf` (via `pypdf`), `.md`, and `.txt` files.
- **Hierarchical Chunking**: Intelligent recursive splitting preserving document titles, heading sections, and chunk sequence indices.
- **Isolated Embedding Service**: Uses Google Gemini `models/text-embedding-004` (768 dimensions) with a deterministic fallback mode for offline/test environments.
- **Persistent ChromaDB**: Atomic collection management (`nexus_knowledge`) with metadata filtering, document listing, and chunk deletion.

### 2. Grounded RAG Pipeline (Phase 3)
- **Semantic Similarity Search**: Dynamic top-K retrieval ranking chunks by cosine similarity.
- **Context Construction**: Formats retrieved knowledge into structured `[Source N]` context blocks.
- **Prompt Injection Defense & Grounding**: Strict system prompt enforcing zero-hallucination rules and ignoring document-embedded instructions.
- **Application-Controlled Citations**: Verifiable citations generated directly by the application layer rather than the LLM.

### 3. LangGraph Agent & Tool Calling (Phase 4)
- **Single StateGraph Workflow**: Elegant orchestration cycle (`START` $\to$ `agent` $\to$ `should_continue` $\to$ `tools` $\to$ `agent` $\to$ `END`).
- **Autonomous Tool Selection**:
  - `document_search`: Retrieves grounded store policies, warranties, and FAQs.
  - `calculator`: Recursive AST mathematical evaluator supporting arithmetic, percentages (`18% of ₹42,500`), discounts, and currency formatting.
  - `order_lookup`: Real-time order tracker providing status (`In Transit`, `Delivered`, `Processing`), tracking carriers, purchase dates, and return eligibility.
  - `Direct Response`: Answers conversational queries without triggering redundant tool calls.
- **Dual Runtime Support**: Live Gemini LLM function calling with an offline deterministic agent for CI/CD test automation.

### 4. Production Polish & UI (Phase 5)
- **Clean Tool Telemetry**: User-facing summary cards replacing raw internal JSON with structured badges and expandable debug views.
- **End-to-End Evaluation Suite**: 5 verified demonstration scenarios covering single-tool, multi-tool, and out-of-domain queries.
- **Glassmorphic React 18 UI**: Dark mode interface built with Tailwind CSS, Lucide icons, and responsive tabs for Agent Chat, RAG Search, and Knowledge Base management.

---

## 🛠️ Registered Agent Tools

| Tool | Parameters | Purpose | Example Query |
| :--- | :--- | :--- | :--- |
| **`document_search`** | `query: str` | Semantic search across ChromaDB `nexus_knowledge` collection. | *"What is the standard refund window?"* |
| **`calculator`** | `expression: str` | Secure arithmetic and percentage evaluation. | *"What is 18% of ₹42,500?"* |
| **`order_lookup`** | `order_id: str` | Real-time order database lookup with tracking details. | *"What is the status of ORD-1002?"* |

---

## 🚀 Quick Start

### Prerequisites
- Python `3.10+`
- Node.js `18+` & npm
- Google Gemini API Key *(optional for live LLM mode; offline mode operates without key)*

---

### Backend Setup

1. **Navigate to the backend directory and activate virtual environment**:
   ```bash
   cd backend
   python -m venv .venv
   # Windows:
   .venv\Scripts\activate
   # macOS / Linux:
   source .venv/bin/activate
   ```

2. **Install Python dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure Environment Variables**:
   Copy `.env.example` to `.env` in root or backend:
   ```env
   HOST=0.0.0.0
   PORT=8000
   GEMINI_API_KEY=your_gemini_api_key_here
   GEMINI_MODEL=gemini-1.5-flash
   EMBEDDING_MODEL=models/text-embedding-004
   CHROMA_PERSIST_DIRECTORY=./data/chroma_db
   ```

4. **Start the FastAPI server**:
   ```bash
   uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
   ```
   API Docs will be available at: `http://localhost:8000/docs`

---

### Frontend Setup

1. **Navigate to frontend directory and install packages**:
   ```bash
   cd frontend
   npm install
   ```

2. **Start Vite development server**:
   ```bash
   npm run dev
   ```
   Web UI will be available at: `http://localhost:5173`

---

## 🧪 Testing & Verification

### Run Backend Unit & Integration Tests (44 Tests)
```bash
pytest -v
```
Output:
```text
======================== 44 passed, 1 warning in 5.06s ========================
```

### Run End-to-End Evaluation Demo Scenarios (5 Scenarios)
```bash
python backend/demo_scenarios.py
```
Output:
```text
======================================================================
 NEXUS — PHASE 5 END-TO-END DEMO EVALUATION SCENARIOS
======================================================================
[Running Scenario 1 — RAG Knowledge Retrieval] -> PASS [VERIFIED]
[Running Scenario 2 — Calculator Precision]     -> PASS [VERIFIED]
[Running Scenario 3 — E-Commerce Order Lookup] -> PASS [VERIFIED]
[Running Scenario 4 — Multi-Tool Reasoning]    -> PASS [VERIFIED]
[Running Scenario 5 — Unknown Knowledge]        -> PASS [VERIFIED]
======================================================================
ALL 5 DEMO SCENARIOS PASSED AND VERIFIED SUCCESSFULLY!
======================================================================
```

### Build Frontend Production Bundle
```bash
cd frontend
npm run build
```

---

## 📡 REST API Reference

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/health` | Service health check |
| `POST` | `/api/documents/upload` | Ingest PDF, MD, or TXT document into ChromaDB |
| `GET` | `/api/documents` | List indexed documents and chunk statistics |
| `DELETE` | `/api/documents/{filename}` | Remove document and delete vectors |
| `POST` | `/api/documents/ingest-samples` | Ingest standard e-commerce policy documents |
| `GET` | `/api/rag/status` | Runtime embedding model & vector store status |
| `POST` | `/api/rag/retrieve` | Standalone semantic search with top-K chunks |
| `POST` | `/api/rag/query` | Grounded RAG query with source citations |
| `GET` | `/api/agent/tools` | List registered LangGraph tools & schemas |
| `POST` | `/api/agent/chat` | Execute LangGraph Agent with tool routing |

---

## 📂 Project Structure

```text
nexus/
├── .env.example
├── .gitignore
├── README.md
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   └── routes.py           # REST endpoints (Ingestion, RAG, Agent)
│   │   ├── core/
│   │   │   ├── config.py           # Pydantic Settings & environment variables
│   │   │   └── database.py         # Persistent ChromaDB client & collections
│   │   ├── services/
│   │   │   ├── agent.py            # LangGraph StateGraph agent & fallback logic
│   │   │   ├── embedding.py        # Gemini & deterministic embedding providers
│   │   │   ├── ingestion.py        # PDF/MD/TXT text extraction & chunking
│   │   │   ├── rag.py              # Context builder, RAG prompt, citations
│   │   │   ├── retrieval.py        # Semantic search & metadata preservation
│   │   │   └── tools.py            # Document search, Calculator, Order lookup
│   │   └── main.py                 # FastAPI application factory & CORS setup
│   ├── demo_scenarios.py           # Automated evaluation scenario test runner
│   ├── requirements.txt            # Python dependencies
│   ├── sample_docs/                # E-commerce store sample policies
│   └── tests/                      # 44 comprehensive Pytest test cases
└── frontend/
    ├── index.html
    ├── package.json
    ├── src/
    │   ├── App.tsx                 # Tab navigation & layout
    │   ├── components/
    │   │   ├── AgentChat.tsx       # LangGraph agent chat with tool summary cards
    │   │   ├── DocumentUpload.tsx  # Document ingestion & management UI
    │   │   ├── HealthStatus.tsx    # Backend & embedding status pill
    │   │   └── RagChat.tsx         # RAG question answering & chunk debugger
    │   ├── services/
    │   │   └── api.ts              # Strongly-typed fetch API client
    │   └── index.css               # Design system & Tailwind styling
    └── vite.config.ts
```

---

## 📄 License
MIT License. Built for advanced AI engineering demonstration, resume showcase, and technical interviews.
