import logging
from sentence_transformers import SentenceTransformer
import numpy as np

logger = logging.getLogger("OfflineEmbeddings")

class OfflineEmbeddings:
    """Offline embeddings wrapper using sentence-transformers (CPU)."""

    def __init__(self, model_name: str = "sentence-transformers/all-MiniLM-L6-v2"):
        logger.info(f"[OfflineEmbeddings] Loading {model_name} on CPU")
        self.model = SentenceTransformer(model_name, device="cpu")

    def embed_query(self, text: str):
        vec = self.model.encode([text], convert_to_numpy=True, device="cpu")
        return vec.astype("float32")

    def embed_documents(self, texts: list):
        vectors = self.model.encode(texts, batch_size=32, convert_to_numpy=True, device="cpu", show_progress_bar=True)
        return vectors.astype("float32")
