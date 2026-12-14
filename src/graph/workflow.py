"""Compiled LangGraph RAG workflow with InMemorySaver for multi-turn state."""

from functools import lru_cache

from langchain_core.messages import HumanMessage
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph

from src.graph.nodes import generate_node, retrieve_node, validate_citations
from src.graph.state import BudgetRAGState


@lru_cache(maxsize=1)
def build_rag_graph():
    """Compile and cache the LangGraph workflow with InMemorySaver."""
    builder = StateGraph(BudgetRAGState)
    builder.add_node("retrieve", retrieve_node)
    builder.add_node("generate", generate_node)

    builder.add_edge(START, "retrieve")
    builder.add_edge("retrieve", "generate")
    builder.add_edge("generate", END)

    checkpointer = InMemorySaver()
    return builder.compile(checkpointer=checkpointer)


def ask_budget_rag(
    question: str,
    thread_id: str = "cli-default",
    doc_type_filter: str | None = None,
    model_name: str | None = None,
) -> dict:
    """Run one turn of the Budget RAG graph and return answer + retrieved sources."""
    graph = build_rag_graph()
    config = {"configurable": {"thread_id": thread_id}}
    result = graph.invoke(
        {
            "messages": [HumanMessage(content=question)],
            "doc_type_filter": doc_type_filter,
            "model_name": model_name,
        },
        config=config,
    )
    answer = result["messages"][-1].content if result.get("messages") else ""
    sources = result.get("retrieved_docs", [])
    return {
        "answer": answer,
        "sources": sources,
        "citation_check": validate_citations(answer, sources),
    }
