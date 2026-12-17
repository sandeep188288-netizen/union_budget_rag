"""Lightweight local embedding wrapper for BAAI/bge-small-en-v1.5 using ONNX Runtime."""

from functools import lru_cache

from huggingface_hub import hf_hub_download
from langchain_core.embeddings import Embeddings
import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer

from src.config import EMBEDDING_MODEL

MAX_TOKENS = 512


class OnnxBgeEmbeddings(Embeddings):
    """Memory-efficient BGE embedder using ONNX Runtime (no PyTorch required)."""

    def __init__(self, model_name: str = EMBEDDING_MODEL, batch_size: int = 32) -> None:
        model_path = hf_hub_download(repo_id=model_name, filename="onnx/model.onnx")
        tokenizer_path = hf_hub_download(repo_id=model_name, filename="tokenizer.json")

        opts = ort.SessionOptions()
        opts.intra_op_num_threads = 1
        opts.inter_op_num_threads = 1

        self._session = ort.InferenceSession(
            model_path,
            sess_options=opts,
            providers=["CPUExecutionProvider"],
        )
        self._input_names = {inp.name for inp in self._session.get_inputs()}
        self._tokenizer = Tokenizer.from_file(tokenizer_path)
        self._batch_size = batch_size

    def _encode_batch(self, texts: list[str]) -> list[list[float]]:
        if hasattr(self._tokenizer, "encode_batch"):
            encoded = self._tokenizer.encode_batch(texts)
        else:
            encoded = [self._tokenizer.encode(t) for t in texts]
        truncated = [e.ids[:MAX_TOKENS] for e in encoded]
        masks = [e.attention_mask[:MAX_TOKENS] for e in encoded]
        max_len = max((len(ids) for ids in truncated), default=1)

        input_ids = np.zeros((len(truncated), max_len), dtype=np.int64)
        attention_mask = np.zeros((len(truncated), max_len), dtype=np.int64)
        for i, (ids, mask) in enumerate(zip(truncated, masks)):
            input_ids[i, : len(ids)] = ids
            attention_mask[i, : len(mask)] = mask

        feed = {
            "input_ids": input_ids,
            "attention_mask": attention_mask,
        }
        if "token_type_ids" in self._input_names:
            feed["token_type_ids"] = np.zeros_like(input_ids, dtype=np.int64)

        outputs = self._session.run(None, feed)[0]
        # BGE uses CLS token pooling (index 0) followed by L2 normalization.
        cls_emb = outputs[:, 0, :]
        norms = np.linalg.norm(cls_emb, axis=1, keepdims=True)
        norms = np.maximum(norms, 1e-12)
        normalized = cls_emb / norms
        return normalized.astype(np.float32).tolist()

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        all_vecs: list[list[float]] = []
        for start in range(0, len(texts), self._batch_size):
            all_vecs.extend(self._encode_batch(texts[start : start + self._batch_size]))
        return all_vecs

    def embed_query(self, text: str) -> list[float]:
        return self._encode_batch([text])[0]


@lru_cache(maxsize=1)
def get_embeddings() -> OnnxBgeEmbeddings:
    """Return a cached ONNX BGE embedding model configured for low RAM usage."""
    return OnnxBgeEmbeddings(model_name=EMBEDDING_MODEL, batch_size=32)
