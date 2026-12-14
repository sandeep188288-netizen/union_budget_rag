"""API routes wrapping the existing LangGraph Budget RAG workflow."""

import uuid

from fastapi import APIRouter, File, HTTPException, UploadFile
from groq import Groq

from api.schemas import (
    ChatRequest,
    ChatResponse,
    CitationCheck,
    DocumentInfo,
    ResetResponse,
    SourceItem,
    TranscriptionResponse,
)
from src.config import (
    BUDGET_DOCUMENTS,
    GROQ_MODEL_BENCHMARK,
    GROQ_MODEL_DEFAULT,
    GROQ_WHISPER_MODEL,
)
from src.graph.workflow import ask_budget_rag
from src.vectorstore.chroma_store import get_vectorstore

router = APIRouter()
VALID_DOC_TYPES = {d.doc_type for d in BUDGET_DOCUMENTS}


def _resolve_model(model: str | None) -> str:
    if not model or model == "20b":
        return GROQ_MODEL_DEFAULT
    if model == "120b":
        return GROQ_MODEL_BENCHMARK
    return model


@router.get("/health")
def health_check() -> dict:
    """Return service status, configured models, and ChromaDB vector count."""
    count = get_vectorstore()._collection.count()
    return {
        "status": "ok",
        "default_model": GROQ_MODEL_DEFAULT,
        "advanced_model": GROQ_MODEL_BENCHMARK,
        "indexed_vectors": count,
    }


@router.get("/documents", response_model=list[DocumentInfo])
def list_documents() -> list[DocumentInfo]:
    """List the 4 official 2026-27 Budget documents available for filtering."""
    return [
        DocumentInfo(
            doc_type=d.doc_type,
            title=d.title,
            filename=d.filename,
            source_url=d.source_url,
            financial_year=d.financial_year,
        )
        for d in BUDGET_DOCUMENTS
    ]


@router.post("/reset", response_model=ResetResponse)
def reset_thread() -> ResetResponse:
    """Create a fresh conversation thread ID for InMemorySaver."""
    return ResetResponse(thread_id=f"web-{uuid.uuid4().hex[:8]}")


@router.post("/chat", response_model=ChatResponse)
def chat(payload: ChatRequest) -> ChatResponse:
    """Run one turn of the Budget RAG LangGraph workflow."""
    doc_filter = payload.doc_type_filter or None
    if doc_filter and doc_filter not in VALID_DOC_TYPES:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid doc_type_filter '{doc_filter}'. Valid options: {sorted(VALID_DOC_TYPES)}",
        )

    thread_id = payload.thread_id or f"web-{uuid.uuid4().hex[:8]}"
    model_id = _resolve_model(payload.model)

    try:
        result = ask_budget_rag(
            question=payload.question.strip(),
            thread_id=thread_id,
            doc_type_filter=doc_filter,
            model_name=model_id,
        )
    except Exception as exc:
        msg = str(exc)
        status = 429 if ("429" in msg or "rate_limit" in msg.lower()) else 500
        raise HTTPException(status_code=status, detail=msg) from exc

    sources = [
        SourceItem(
            doc_type=str(s.get("doc_type", "")),
            title=str(s.get("title", "")),
            page=s.get("page", ""),
            printed_page=str(s.get("printed_page", "")),
            section=str(s.get("section", "")),
            source_url=str(s.get("source_url", "")),
            score=float(s.get("score", 0.0)),
            is_table_chunk=bool(s.get("is_table_chunk", False)),
            snippet=" ".join(str(s.get("content", "")).splitlines())[:220],
        )
        for s in result.get("sources", [])
    ]

    return ChatResponse(
        answer=result.get("answer", ""),
        thread_id=thread_id,
        model=model_id,
        sources=sources,
        citation_check=CitationCheck(**result["citation_check"]),
    )


@router.post("/voice/transcribe", response_model=TranscriptionResponse)
async def transcribe_voice(file: UploadFile = File(...)) -> TranscriptionResponse:
    """Transcribe English, Hindi, or Hinglish audio via Groq whisper-large-v3-turbo."""
    audio_bytes = await file.read()
    if not audio_bytes:
        raise HTTPException(status_code=400, detail="Empty audio recording received.")
    if len(audio_bytes) > 15 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="Audio file exceeds 15 MB limit.")

    filename = file.filename or "recording.webm"
    try:
        client = Groq()
        transcription = client.audio.transcriptions.create(
            file=(filename, audio_bytes),
            model=GROQ_WHISPER_MODEL,
            prompt=(
                "Indian Union Budget 2026-27, fiscal deficit, capex, crore, lakh crore, "
                "FRBM, LRS, TCS, customs duty, Hindi and English."
            ),
            response_format="json",
        )
    except Exception as exc:
        msg = str(exc)
        status = 429 if ("429" in msg or "rate_limit" in msg.lower()) else 500
        raise HTTPException(status_code=status, detail=msg) from exc

    text = (getattr(transcription, "text", "") or "").strip()
    return TranscriptionResponse(text=text, model=GROQ_WHISPER_MODEL)
