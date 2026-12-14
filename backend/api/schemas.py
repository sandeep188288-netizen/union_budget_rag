"""Pydantic schemas for the Union Budget 2026-27 RAG FastAPI backend."""

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    """Incoming chat turn payload."""

    question: str = Field(..., min_length=1, max_length=2000)
    thread_id: str | None = Field(default=None, description="Conversation thread ID for InMemorySaver")
    doc_type_filter: str | None = Field(
        default=None,
        description="Optional filter: speech, tax_memo, budget_glance, or frbm",
    )
    model: str | None = Field(
        default=None,
        description="Optional model alias ('20b', '120b') or full Groq model ID",
    )


class SourceItem(BaseModel):
    """Retrieved document chunk metadata."""

    doc_type: str
    title: str
    page: int | str
    printed_page: str = ""
    section: str = ""
    source_url: str = ""
    score: float
    is_table_chunk: bool = False
    snippet: str = ""


class CitationCheck(BaseModel):
    """Validation result for inline [doc_type, p.X] citations."""

    total_citations: int
    invalid_citations: list[str]
    all_valid: bool


class ChatResponse(BaseModel):
    """Grounded RAG response with verified citations and sources."""

    answer: str
    thread_id: str
    model: str
    sources: list[SourceItem]
    citation_check: CitationCheck


class ResetResponse(BaseModel):
    """Fresh conversation thread ID."""

    thread_id: str


class DocumentInfo(BaseModel):
    """Official Budget 2026-27 PDF metadata."""

    doc_type: str
    title: str
    filename: str
    source_url: str
    financial_year: str


class TranscriptionResponse(BaseModel):
    """Transcribed voice query returned from Groq Whisper."""

    text: str
    model: str
