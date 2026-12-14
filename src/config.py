"""Central configuration for the Indian Union Budget 2026-27 RAG application."""

from dataclasses import dataclass
import os
from pathlib import Path

# Project paths
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
RAW_PDF_DIR = Path(os.getenv("RAW_PDF_DIR", str(DATA_DIR / "raw_pdfs")))
PROCESSED_DATA_DIR = Path(os.getenv("PROCESSED_DATA_DIR", str(DATA_DIR / "processed")))
CHROMA_PERSIST_DIR = Path(os.getenv("CHROMA_PERSIST_DIR", str(DATA_DIR / "chroma_db")))
AUDIT_REPORT_PATH = DATA_DIR / "audit_report.md"

# Model identifiers (Groq API + local HuggingFace embeddings)
GROQ_MODEL_DEFAULT = os.getenv("GROQ_MODEL", "openai/gpt-oss-20b")
GROQ_MODEL_BENCHMARK = "openai/gpt-oss-120b"
GROQ_WHISPER_MODEL = os.getenv("GROQ_WHISPER_MODEL", "whisper-large-v3-turbo")
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "BAAI/bge-small-en-v1.5")
EMBEDDING_DIMENSIONS = 384
CHROMA_COLLECTION_NAME = "union_budget_2026_27"

# Provisional chunking parameters (subject to A2.2 / A4 retrieval evaluation)
CHUNK_SIZE = 1000
CHUNK_OVERLAP = 150
KEEP_TABLES_INTACT = True

# Table deduplication policy (A1.1):
# 1. Retain clean PyMuPDF4LLM Markdown tables.
# 2. Replace inaccurate PyMuPDF4LLM tables with PDFPlumber Markdown output.
# 3. Append only genuinely missing tables detected by PDFPlumber.
TABLE_DEDUP_POLICY = "retain_clean_replace_inaccurate_append_missing"
REQUIRED_METADATA_KEYS = ("doc_type", "title", "source_file", "page", "section", "has_table", "financial_year")


@dataclass(frozen=True)
class DocumentSpec:
    """Metadata specification for an official Budget PDF."""

    filename: str
    doc_type: str
    title: str
    source_url: str
    financial_year: str = "2026-27"


BUDGET_DOCUMENTS: tuple[DocumentSpec, ...] = (
    DocumentSpec(
        filename="budget_speech.pdf",
        doc_type="speech",
        title="Budget Speech (2026-27)",
        source_url="https://www.indiabudget.gov.in/doc/budget_speech.pdf",
    ),
    DocumentSpec(
        filename="memo.pdf",
        doc_type="tax_memo",
        title="Memorandum Explaining Finance Bill",
        source_url="https://www.indiabudget.gov.in/doc/memo.pdf",
    ),
    DocumentSpec(
        filename="budget_at_a_glance.pdf",
        doc_type="budget_glance",
        title="Budget at a Glance (Complete)",
        source_url="https://www.indiabudget.gov.in/doc/Budget_at_Glance/budget_at_a_glance.pdf",
    ),
    DocumentSpec(
        filename="frbm1.pdf",
        doc_type="frbm",
        title="FRBM / Fiscal Policy Statements",
        source_url="https://www.indiabudget.gov.in/doc/frbm1.pdf",
    ),
)
