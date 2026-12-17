# Indian Union Budget 2026–27 RAG

Modular Retrieval-Augmented Generation (RAG) assistant for the **Indian Union Budget 2026–27** with a terminal CLI, FastAPI backend, React + Tailwind CSS frontend, and Groq Whisper voice input.

---

## Architecture & Stack

- **Dataset (4 Official PDFs, 206 Pages):**
  - `budget_speech.pdf` (65 pages)
  - `memo.pdf` (100 pages — Memorandum Explaining Finance Bill)
  - `budget_at_a_glance.pdf` (25 pages — Complete, bilingual Hindi/English)
  - `frbm1.pdf` (16 pages — FRBM / Fiscal Policy Statements)
- **PDF Parsing & Chunking:** `PyMuPDF4LLM` + `PDFPlumber` table-deduplicated hybrid (`657` chunks, `<= 512` BGE tokens)
- **Embeddings & Vector Store:** Local `BAAI/bge-small-en-v1.5` (384 dims) + persistent ChromaDB (`data/chroma_db/`)
- **Orchestration & State:** LangChain + LangGraph (`InMemorySaver`)
- **LLMs (Groq):** `openai/gpt-oss-20b` (default) and `openai/gpt-oss-120b` (advanced)
- **Voice Input (Groq):** `whisper-large-v3-turbo` via `POST /api/voice/transcribe` (English, Hindi, Hinglish)
- **Web Stack:** FastAPI (`api/`) + React + Vite + Tailwind CSS + Lucide React (`frontend/`)

---

## Quick Start

### 1. Python Environment (`.venv`)
```bash
source .venv/bin/activate
cd backend
python -m pip install -r requirements.txt
cp .env.example .env
# Add your GROQ_API_KEY in backend/.env
```

### 2. Ingestion Pipeline (Already Built in `backend/data/chroma_db/`)
```bash
cd backend
python -m src.ingestion.downloader
python -m src.ingestion.parser
python -m src.ingestion.chunker
python -m src.ingestion.validate_chunks
python -m src.vectorstore.chroma_store
```

### 3. Run Terminal CLI
```bash
source .venv/bin/activate
cd backend
python -m src.cli.main
```

### 4. Run Web App (FastAPI + React)
**Terminal 1 (Backend):**
```bash
source .venv/bin/activate
cd backend
uvicorn api.main:app --reload --port 8000
```

**Terminal 2 (Frontend):**
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173`.

---

## Deployment

### 1. Backend (`backend/` → Render / Railway / Docker)
- **Dockerfile:** `backend/Dockerfile` pre-builds the 657-vector ChromaDB index from `backend/data/processed/chunks.jsonl` and starts `uvicorn api.main:app`.
- **Render Blueprint:** `render.yaml` at the repo root is pre-configured for `backend/`.
- **Required Env Vars:**
  - `GROQ_API_KEY` — Your Groq API key
  - `ALLOWED_ORIGINS` — Your deployed frontend URL (e.g. `https://union-budget-rag.vercel.app`)

### 2. Frontend (`frontend/` → Vercel)
- **Root Directory:** `frontend`
- **Build Command:** `npm run build` | **Output Directory:** `dist`
- **Required Env Var:**
  - `VITE_API_BASE_URL` — Your deployed backend `/api` URL (e.g. `https://union-budget-rag-api.onrender.com/api`)
