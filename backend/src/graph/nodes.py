"""LangGraph nodes: retrieval from ChromaDB and grounded generation via Groq."""

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langchain_groq import ChatGroq

from src.config import GROQ_MODEL_DEFAULT
from src.graph.state import BudgetRAGState
from src.vectorstore.chroma_store import get_vectorstore

SYSTEM_PROMPT = """You are an accurate, concise assistant for the Indian Union Budget 2026-27.
Answer ONLY using the provided retrieved context from official Budget 2026-27 documents.

Rules:
1. Preserve exact numbers, percentages, and units (e.g., ₹ crore, lakh crore, % of GDP) from the context.
2. ALWAYS cite sources inline using exact ASCII square brackets: [doc_type, p.X] (for example: [frbm, p.13], [budget_glance, p.13], [tax_memo, p.50], [speech, p.8]).
   - ONLY copy the exact CitationTag [doc_type, p.X] from the context header.
   - NEVER use paragraph numbers as page numbers (e.g., paragraph 96 is NOT p.96), NEVER use filenames like [budget_speech, ...], and NEVER use 【...】 or [1].
3. If the retrieved context does not contain the answer (including out-of-scope questions), clearly state that the Budget 2026-27 documents do not contain that information—do not guess or invent numbers.
4. Keep answers clear and structured; use bullet points or compact tables when comparing figures."""


def _latest_user_question(messages: list) -> str:
    for msg in reversed(messages):
        if isinstance(msg, HumanMessage):
            return str(msg.content)
        if isinstance(msg, dict) and msg.get("role") == "user":
            return str(msg.get("content", ""))
    return ""


FOLLOWUP_RE = None


def _is_followup(question: str) -> bool:
    import re

    q = question.lower().strip()
    if q.startswith(("what about", "how about", "and ", "also ")):
        return True
    return bool(re.search(r"\b(it|its|that|this|those|these|they|them|same|earlier|previous)\b", q))


def _retrieval_query(messages: list) -> str:
    """Include the prior user turn only for follow-up questions with pronouns/ellipses."""
    user_turns = [
        str(m.content) if isinstance(m, HumanMessage) else str(m.get("content", ""))
        for m in messages
        if isinstance(m, HumanMessage) or (isinstance(m, dict) and m.get("role") == "user")
    ]
    if not user_turns:
        return ""
    latest = user_turns[-1]
    if len(user_turns) > 1 and _is_followup(latest):
        return f"{user_turns[-2]} {latest}"
    return latest


def retrieve_node(state: BudgetRAGState) -> dict:
    """Retrieve top-k relevant Budget chunks from persistent ChromaDB."""
    query = _retrieval_query(state["messages"])
    doc_filter = state.get("doc_type_filter")
    chroma_filter = {"doc_type": doc_filter} if doc_filter else None

    store = get_vectorstore()
    results = store.similarity_search_with_relevance_scores(
        query=query,
        k=5,
        filter=chroma_filter,
    )

    retrieved = []
    for doc, score in results:
        meta = dict(doc.metadata)
        retrieved.append(
            {
                "content": doc.page_content,
                "score": round(float(score), 4),
                "doc_type": meta.get("doc_type", ""),
                "title": meta.get("title", ""),
                "page": meta.get("page", ""),
                "printed_page": meta.get("printed_page", ""),
                "section": meta.get("section", ""),
                "source_url": meta.get("source_url", ""),
                "is_table_chunk": meta.get("is_table_chunk", False),
            }
        )
    return {"retrieved_docs": retrieved}


def _format_context(retrieved_docs: list[dict]) -> str:
    if not retrieved_docs:
        return "No relevant context retrieved."
    blocks = []
    for d in retrieved_docs:
        header = (
            f"CitationTag: [{d['doc_type']}, p.{d['page']}] | "
            f"Document: {d['title']} | Section: {d['section']} | Score: {d['score']:.3f}"
        )
        blocks.append(f"{header}\n{d['content']}")
    return "\n\n---\n\n".join(blocks)


def _normalize_citations(text: str) -> str:
    """Convert occasional fullwidth brackets 【doc, p.X】 to standard ASCII [doc, p.X]."""
    return text.replace("【", "[").replace("】", "]")


def validate_citations(answer: str, retrieved_docs: list[dict]) -> dict:
    """Validate all [doc_type, p.X] citations in the answer against retrieved metadata."""
    import re

    found = re.findall(r"\[([a-z_]+),\s*p\.?\s*(\d+)\]", answer, flags=re.I)
    valid_pairs = {(str(d["doc_type"]).lower(), int(d["page"])) for d in retrieved_docs if d.get("page")}
    invalid = [f"[{doc}, p.{pg}]" for doc, pg in found if (doc.lower(), int(pg)) not in valid_pairs]
    return {
        "total_citations": len(found),
        "invalid_citations": invalid,
        "all_valid": len(invalid) == 0,
    }


def generate_node(state: BudgetRAGState) -> dict:
    """Generate a grounded, cited response using Groq LLM and conversation history."""
    model_id = state.get("model_name") or GROQ_MODEL_DEFAULT
    llm = ChatGroq(model=model_id, temperature=0.1, max_retries=2)

    context_text = _format_context(state.get("retrieved_docs", []))
    question = _latest_user_question(state["messages"])

    # Include recent conversation turns (excluding the current question) for follow-ups.
    history = state["messages"][:-1][-6:]
    prompt_messages = [
        SystemMessage(content=SYSTEM_PROMPT),
        *history,
        HumanMessage(
            content=(
                f"Retrieved Budget 2026-27 Context:\n{context_text}\n\n"
                f"User Question: {question}"
            )
        ),
    ]

    response = llm.invoke(prompt_messages)
    cleaned = _normalize_citations(str(response.content))
    return {"messages": [AIMessage(content=cleaned)]}
