# app/retriever/reranker.py
from typing import List
import numpy as np
from sentence_transformers import SentenceTransformer

class LocalReranker:
    def __init__(self, model_name: str = None):
        self.model_name = model_name or "sentence-transformers/all-MiniLM-L6-v2"
        self.bi_encoder = SentenceTransformer(self.model_name, device="cpu")

    def _cosine_sim(self, a: np.ndarray, b: np.ndarray):
        a_norm = a / (np.linalg.norm(a, axis=-1, keepdims=True) + 1e-9)
        b_norm = b / (np.linalg.norm(b, axis=-1, keepdims=True) + 1e-9)
        return (a_norm * b_norm).sum(axis=-1)

    def rerank(self, query: str, docs: List):
        if not docs:
            return docs
        texts = [d.page_content for d in docs]
        q_vec = self.bi_encoder.encode([query], convert_to_numpy=True, device="cpu")
        d_vecs = self.bi_encoder.encode(texts, convert_to_numpy=True, device="cpu")
        scores = self._cosine_sim(d_vecs, q_vec)
        ranked = sorted(zip(docs, scores), key=lambda x: x[1], reverse=True)
        return [d for d, _ in ranked]

