"""LangGraph state schema for the Indian Union Budget 2026-27 RAG workflow."""

from typing import Annotated, TypedDict

from langchain_core.messages import AnyMessage
from langgraph.graph.message import add_messages


class BudgetRAGState(TypedDict):
    """Conversation and retrieval state persisted across turns by InMemorySaver."""

    messages: Annotated[list[AnyMessage], add_messages]
    doc_type_filter: str | None
    model_name: str | None
    retrieved_docs: list[dict]
