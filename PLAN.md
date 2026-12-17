# Indian Union Budget 2026–27 RAG — Project Plan

> **Rule:** Always read `PLAN.md` before starting any task, and update it after every completed sub-phase.

---

## 1. Project Objectives
- Build a modular, accurate Retrieval-Augmented Generation (RAG) application for the **Indian Union Budget 2026–27** and related fiscal documents.
- Start with a **terminal-based (CLI) application (Milestones A1–A4)** to validate retrieval, table parsing, and answer quality.
- Transition cleanly to a **FastAPI + React + Tailwind CSS web application (Milestones B1–B2)** once terminal testing meets accuracy goals.
- Minimize computational load on the local MacBook (defer heavy ML installs until A2.3, process PDFs sequentially, use lightweight local embeddings, and offload LLM inference to Groq).

---

## 2. Architecture & Technology Stack

### Modular Directory Layout
```text
budget_rag/
├── PLAN.md
├── README.md
├── .gitignore
├── .venv/                   # Python 3.12 virtual environment
├── backend/
│   ├── requirements.txt
│   ├── .env / .env.example
│   ├── data/
│   │   ├── raw_pdfs/        # Official downloaded PDFs (4 PDFs, 206 pages)
│   │   ├── processed/       # Parsed JSONL + validated chunks.jsonl
│   │   ├── audit_report.md  # Phase 1D multi-parser audit report
│   │   └── chroma_db/       # Persistent local ChromaDB store (657 vectors)
│   ├── src/
│   │   ├── config.py        # Central settings
│   │   ├── ingestion/       # downloader.py, audit_pdfs.py, parser.py, chunker.py, validate_chunks.py
│   │   ├── vectorstore/     # HuggingFace embeddings & ChromaDB
│   │   ├── graph/           # LangGraph state, nodes, workflow (InMemorySaver)
│   │   └── cli/             # Terminal chat interface
│   ├── api/                 # FastAPI backend (chat, voice/transcribe, health, documents, reset)
│   └── tests/               # A4 benchmark & Pre-Track-B validation suite
└── frontend/                # React + Vite + Tailwind CSS + Lucide UI
```

### Technology Stack (Reconciled with Audit)
- **Environment:** Python 3.12 (`3.12.16`) + `.venv` + `pip` + `requirements.txt`
- **Orchestration & State:** LangChain + LangGraph (`InMemorySaver` for CLI; persistent DB checkpointer in B1 if needed)
- **LLM (Cloud API):** Groq — `openai/gpt-oss-20b` (initial) and `openai/gpt-oss-120b` (benchmark candidate)
- **Embeddings (Local):** `BAAI/bge-small-en-v1.5` (384 dims) via `langchain-huggingface`
- **Vector Store:** Persistent local ChromaDB (`data/chroma_db/`)
- **PDF Parsing:** `PyMuPDF4LLM` + `PDFPlumber` hybrid **without duplicate tables** (0 scanned pages; no OCR needed)
- **Web Stack (Post-CLI):** FastAPI (B1) + React + Tailwind CSS (B2)

---

## 3. Official PDF Sources (2026–27 — Verified, 206 Pages Total)
1. **Budget Speech:** `https://www.indiabudget.gov.in/doc/budget_speech.pdf` *(65 pages, 0.65 MB, 16 tables)*
2. **Tax Memorandum:** `https://www.indiabudget.gov.in/doc/memo.pdf` *(100 pages, 2.98 MB, 63 tables)*
3. **Budget at a Glance (Complete):** `https://www.indiabudget.gov.in/doc/Budget_at_Glance/budget_at_a_glance.pdf` *(25 pages, 2.62 MB, 75 tables, bilingual Hindi/English + chart picture text)*
4. **Fiscal Policy (FRBM):** `https://www.indiabudget.gov.in/doc/frbm1.pdf` *(16 pages, 1.55 MB, 2 tables)*

---

## 4. Development Roadmap (A1–A4 Terminal First → B1–B2 Web App)

### Track A: Terminal-Based RAG Application
- **A1 — Environment, Dataset Audit & Parsing Design**
  - *Completed:* 1A (`.venv` & modular skeleton), 1B (`pip` + `requirements.txt` audit deps), 1C (4 official PDFs downloaded & verified), 1D (sequential audit in `data/audit_report.md`: 206 pages, 156 tables, 0 scanned pages), A1.1 (table deduplication rules locked), A1.2 (`src/config.py` created).
- **A2 — Ingestion, Chunking & Local Vector Store *(Heavy ML Deps Deferred Until A2.3)***
  - **A2.1 — Hybrid PDF Parser (`src/ingestion/parser.py`):** Extract Markdown + deduplicated tables sequentially using `PyMuPDF4LLM` + `PDFPlumber` (`import pymupdf`); verify output on sample pages before chunking.
  - **A2.2 — Metadata-Rich Chunker (`src/ingestion/chunker.py`):** Split prose with provisional overlap (`1000` / `150`) while keeping Markdown tables intact; install `langchain-text-splitters` during A2.2 if required; attach `doc_type`, `page`, `section`, `source_file`, `has_table`, and `financial_year` metadata; inspect chunk counts/sizes in terminal.
  - **A2.3 — Install Embedding & Vector Store Deps:** Install `langchain-huggingface`, `sentence-transformers`, `langchain-chroma`, and `chromadb` via `pip` and update `requirements.txt`.
  - **A2.4 — Build Persistent ChromaDB Index (`src/vectorstore/`):** Embed chunks sequentially with `BAAI/bge-small-en-v1.5` into `data/chroma_db/` and verify with terminal similarity-search queries.
- **A3 — LangGraph RAG Core & Terminal CLI**
  - Install `langchain-groq`, `langgraph`, `python-dotenv`; implement `src/graph/` (`state.py`, `nodes.py`, `workflow.py` with `InMemorySaver`) and `src/cli/main.py` using Groq `openai/gpt-oss-20b`.
- **A4 — Retrieval Tuning & LLM Benchmarking**
  - Evaluate prose and financial table Q&A accuracy; benchmark `openai/gpt-oss-20b` vs `openai/gpt-oss-120b` (accuracy, latency, reasoning, rate limits).

### Track B: Web Application (Only After A1–A4 Terminal Testing Passes)
- **B1 — FastAPI Backend (`api/`):** Expose compiled LangGraph workflow via REST/streaming endpoints; evaluate upgrading `InMemorySaver` to a persistent checkpointer.
- **B2 — React + Tailwind CSS Frontend (`frontend/`):**
  - **B2.1 — Scaffold:** Vite + React + Tailwind CSS + `lucide-react` + `react-markdown` + `remark-gfm`, `.env.example` (`VITE_API_BASE_URL`), Warm Editorial tokens (`#FDFBF7`, `#9E472A`, `#1A1918`, `#E4DDD5`).
  - **B2.2 — UI Components:** Collapsible sidebar, document filter, model selector (`20B` default / `120B` advanced), conversation list, Markdown/table message renderer, clickable `[doc_type, p.X]` citations, and source drawer (Lucide icons only; no emojis/gradients/glassmorphism).
  - **B2.3 — API Integration:** `src/api/client.js` wired to `/api/health`, `/api/documents`, `/api/chat`, `/api/reset` with loading & error states.
  - **B2.4 — Responsive & E2E Testing:** Verify `npm run build` and test DevTools widths (`320px`, `375px`, `768px`, `1024px`, `1440px`) with zero overflow/clipping.
  - **B2.5 — Voice Input (`whisper-large-v3-turbo`):** Add `python-multipart`, `POST /api/voice/transcribe` (reusing server-side `GROQ_API_KEY`, supporting English/Hindi/Hinglish), `useVoiceRecorder.js` (`MediaRecorder`), and Lucide `Mic`/`Square` controls in `ChatInput.jsx` (inserts text without auto-submitting).

---

## 5. Technical Decisions

### Approved (Reconciled)
- **Environment:** Python `3.12.16` with `.venv`, `pip`, and `requirements.txt` in project root.
- **Dataset:** 4 official 2026–27 PDFs (206 pages total), including complete `budget_at_a_glance.pdf`.
- **LLM:** Groq API — `openai/gpt-oss-20b` initial, `openai/gpt-oss-120b` benchmark candidate.
- **Embeddings & Vector Store:** Local `BAAI/bge-small-en-v1.5` (384 dims) + persistent ChromaDB (`data/chroma_db/`).
- **PDF Parsing & Deduplication:** `PyMuPDF4LLM` + `PDFPlumber` hybrid (retain clean `PyMuPDF4LLM` tables, replace inaccurate tables with `PDFPlumber` output, append only genuinely missing tables); no OCR required (0 scanned pages).
- **Central Config:** `src/config.py` created with paths, model IDs, metadata keys, and provisional chunking parameters (`CHUNK_SIZE=1000`, `CHUNK_OVERLAP=150`, `KEEP_TABLES_INTACT=True`).
- **Orchestration & UI Order:** LangChain + LangGraph (`InMemorySaver`); terminal CLI (A1–A4) before FastAPI + React + Tailwind (B1–B2).

### Pending (Provisional / To Finalize During A2.2 & A4)
- Finalize `CHUNK_SIZE` and `CHUNK_OVERLAP` after A2.2 chunk inspection and A4 retrieval evaluation.

---

## 6. Human-in-the-Loop Approval Rules
1. Explain every package, command, and technical decision before execution.
2. Require explicit user approval before every implementation step or sub-milestone.
3. Provide manual terminal commands when execution is needed; read `PLAN.md` before starting any task and update it after every completed sub-phase.
4. Keep code modular (no large monolithic files) and minimize MacBook resource usage.

---

## 7. Acceptance Criteria & Progress Checklist
- [x] **A1 (1A):** `.venv` (Python 3.12.16) and modular skeleton verified
- [x] **A1 (1B):** Lightweight PDF/audit dependencies installed via `pip` and recorded in `requirements.txt`
- [x] **A1 (1C):** All 4 official 2026–27 PDFs downloaded and verified (206 pages total)
- [x] **A1 (1D):** Audit report completed ([data/audit_report.md](file:///Users/sandeepkushwaha/Desktop/budget_rag/data/audit_report.md): 206 pages, 156 tables, 0 scanned pages)
- [x] **A1.1–A1.2:** Parsing deduplication rules & `src/config.py` approved
- [x] **A2.1:** Hybrid PDF parser (`src/ingestion/parser.py`) verified on all 206 pages (`0` errors, `data/processed/*.jsonl`)
- [x] **A2.2:** Metadata-rich chunker (`src/ingestion/chunker.py`) + pre-indexing validation (`src/ingestion/validate_chunks.py`) verified (`657` chunks, `max=512` BGE tokens, `0` oversized, `0` lost tables)
- [x] **A2.3:** Embedding & ChromaDB dependencies installed via `pip` (`torch 2.15.0` MPS, `chromadb 1.5.9`, `sentence-transformers 6.3.0`, `pip check` clean)
- [x] **A2.4:** Persistent ChromaDB index built with `BAAI/bge-small-en-v1.5` and tested (`657` vectors in `12.65s`, 3 sanity queries verified)
- [x] **A3:** Terminal CLI + LangGraph (`InMemorySaver`) working end-to-end (`openai/gpt-oss-20b` + citations verified)
- [x] **A4:** Accuracy & `openai/gpt-oss-20b` vs `openai/gpt-oss-120b` benchmark complete (`5/5` retrieval hits, `data/benchmark_a4_report.md`)
- [x] **Pre-Track-B Validation:** 18-case suite verified (`15/18` PASS: `100%` on numerical, cross-doc, memory, reset, out-of-scope, 120B, error handling; `data/pre_track_b_report.md`)
- [x] **B1:** FastAPI backend ready (`/api/health`, `/api/documents`, `/api/chat`, `/api/reset` verified)
- [x] **B2.1:** React + Vite + Tailwind + Lucide scaffolded in `frontend/` (`npm run dev` verified)
- [x] **B2.2:** Modular Warm Editorial UI components built (`Sidebar`, `MessageList`, `SourceDrawer`, `ChatInput`)
- [x] **B2.3:** FastAPI integration & thread/error handling verified
- [ ] **B2.4:** Responsive layout verified across 320px, 375px, 768px, 1024px, 1440px (`npm run build` passed in 1.43s)
- [x] **B2.5:** Voice input (`POST /api/voice/transcribe` + `useVoiceRecorder.js` + `ChatInput.jsx`) verified
- [x] **Restructure:** Moved all backend modules (`api/`, `src/`, `tests/`, `data/`, `requirements.txt`, `.env*`) into `backend/` cleanly without breaking imports or ChromaDB index
- [x] **Deployment & Profile Links:** Added GitHub & LinkedIn links in `frontend/` (`Sidebar.jsx`, `App.jsx`), added `backend/Dockerfile`, `render.yaml`, `frontend/vercel.json`, and `ALLOWED_ORIGINS` CORS support
