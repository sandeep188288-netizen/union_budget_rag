"""Local HuggingFace embedding wrapper for BAAI/bge-small-en-v1.5."""

from functools import lru_cache

from langchain_huggingface import HuggingFaceEmbeddings
import torch

from src.config import EMBEDDING_MODEL


def _select_device() -> str:
    """Use Apple Silicon MPS when available, otherwise CPU."""
    if torch.backends.mps.is_available():
        return "mps"
    return "cpu"


@lru_cache(maxsize=1)
def get_embeddings() -> HuggingFaceEmbeddings:
    """Return a cached local BGE embedding model configured for low MacBook load."""
    device = _select_device()
    return HuggingFaceEmbeddings(
        model_name=EMBEDDING_MODEL,
        model_kwargs={"device": device},
        encode_kwargs={
            "normalize_embeddings": True,
            "batch_size": 32,
        },
    )
