"""Persistent local ChromaDB indexing and retrieval for Union Budget 2026-27."""

import argparse
from functools import lru_cache
import gc
import json
from pathlib import Path
import sys
import time

from langchain_chroma import Chroma
from langchain_core.documents import Document
from rich.console import Console
from rich.table import Table

from src.config import CHROMA_COLLECTION_NAME, CHROMA_PERSIST_DIR, PROCESSED_DATA_DIR
from src.vectorstore.embeddings import get_embeddings

CHUNKS_PATH = PROCESSED_DATA_DIR / "chunks.jsonl"
BATCH_SIZE = 64

SANITY_QUERIES = [
    "What is the fiscal deficit target for 2026-27?",
    "What are the income tax or customs duty changes?",
    "Composition of expenditure and capital expenditure in lakh crore",
]


def _sanitize_metadata(meta: dict) -> dict[str, str | int | float | bool]:
    """Ensure all metadata values are Chroma-compatible primitives (no None)."""
    clean: dict[str, str | int | float | bool] = {}
    for k, v in meta.items():
        if v is None:
            clean[k] = ""
        elif isinstance(v, (str, int, float, bool)):
            clean[k] = v
        else:
            clean[k] = str(v)
    return clean


def load_chunks(chunks_path: Path = CHUNKS_PATH) -> list[dict]:
    """Load validated chunks from data/processed/chunks.jsonl."""
    if not chunks_path.exists():
        raise FileNotFoundError(f"Missing {chunks_path}. Run A2.2 chunker & validator first.")
    return [
        json.loads(line)
        for line in chunks_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


@lru_cache(maxsize=1)
def get_vectorstore(persist_dir: Path = CHROMA_PERSIST_DIR) -> Chroma:
    """Open and cache the persistent ChromaDB collection."""
    persist_dir.mkdir(parents=True, exist_ok=True)
    return Chroma(
        collection_name=CHROMA_COLLECTION_NAME,
        embedding_function=get_embeddings(),
        persist_directory=str(persist_dir),
    )


def get_retriever(k: int = 5, search_type: str = "similarity"):
    """Return a LangChain retriever backed by the persistent ChromaDB store."""
    return get_vectorstore().as_retriever(search_type=search_type, search_kwargs={"k": k})


def build_index(rebuild: bool = False) -> tuple[int, float]:
    """Embed and index all validated chunks in small batches into ChromaDB."""
    chunks = load_chunks()
    store = get_vectorstore()
    existing = store._collection.count()

    if existing == len(chunks) and not rebuild:
        return existing, 0.0

    if existing > 0 and rebuild:
        store.reset_collection()

    t0 = time.perf_counter()
    for start in range(0, len(chunks), BATCH_SIZE):
        batch = chunks[start : start + BATCH_SIZE]
        docs = [
            Document(page_content=c["text"], metadata=_sanitize_metadata(c["metadata"]))
            for c in batch
        ]
        ids = [c["id"] for c in batch]
        store.add_documents(documents=docs, ids=ids)
        gc.collect()

    elapsed = time.perf_counter() - t0
    return store._collection.count(), elapsed


def run_sanity_checks(k: int = 3) -> None:
    """Run sample similarity searches and display top hits in terminal."""
    console = Console()
    store = get_vectorstore()

    for query in SANITY_QUERIES:
        results = store.similarity_search_with_relevance_scores(query, k=k)
        table = Table(title=f"Sanity Query: {query}")
        table.add_column("Score", justify="right", style="green")
        table.add_column("Doc Type", style="cyan")
        table.add_column("Page", justify="right")
        table.add_column("Table?", justify="center")
        table.add_column("Snippet", style="white")

        for doc, score in results:
            m = doc.metadata
            snippet = " ".join(doc.page_content.splitlines())[:110] + "..."
            table.add_row(
                f"{score:.3f}",
                str(m.get("doc_type", "")),
                str(m.get("page", "")),
                "Yes" if m.get("is_table_chunk") else "No",
                snippet,
            )
        console.print(table)


def main() -> int:
    parser = argparse.ArgumentParser(description="Build and verify Budget 2026-27 ChromaDB index.")
    parser.add_argument("--rebuild", action="store_true", help="Reset and rebuild the Chroma collection.")
    args = parser.parse_args()

    console = Console()
    count, elapsed = build_index(rebuild=args.rebuild)
    if elapsed == 0.0:
        console.print(f"[green]ChromaDB already up to date ({count} vectors in {CHROMA_PERSIST_DIR}).[/green]")
    else:
        console.print(f"[green]Indexed {count} vectors into {CHROMA_PERSIST_DIR} in {elapsed:.2f}s.[/green]")

    run_sanity_checks(k=3)
    return 0


if __name__ == "__main__":
    sys.exit(main())
