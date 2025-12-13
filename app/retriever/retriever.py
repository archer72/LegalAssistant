# app/retriever/retriever.py
import os
import json
import faiss
from typing import List
from app.embeddings.offline_embeddings import OfflineEmbeddings
from app.retriever.reranker import LocalReranker
from app.utils.logger import get_logger

logger = get_logger("retriever")

class SimpleDocument:
    def __init__(self, text: str, metadata: dict):
        self.page_content = text
        self.metadata = metadata

class Retriever:
    def __init__(self, index_dir: str, embedding_model: str, reranker_model: str = None):
        if not os.path.exists(index_dir):
            raise FileNotFoundError(f"Index dir not found: {index_dir}")
        self.index = faiss.read_index(os.path.join(index_dir, "faiss.index"))
        docs_json_path = os.path.join(index_dir, "docs.json")
        if not os.path.exists(docs_json_path):
            raise FileNotFoundError(f"docs.json missing in index dir: {docs_json_path}")
        with open(docs_json_path, "r", encoding="utf-8") as f:
            raw = json.load(f)
        self.docs = [SimpleDocument(entry["text"], entry["metadata"]) for entry in raw]
        logger.info(f"Loaded {len(self.docs)} chunks.")
        self.emb = OfflineEmbeddings(embedding_model)
        self.reranker = LocalReranker(reranker_model) if reranker_model else None

    async def retrieve(self, query: str, k: int = 8) -> List[SimpleDocument]:
        qvec = self.emb.embed_query(query).astype("float32").reshape(1, -1)
        distances, indices = self.index.search(qvec, k)
        retrieved = [self.docs[i] for i in indices[0] if 0 <= i < len(self.docs)]
        if self.reranker:
            retrieved = self.reranker.rerank(query, retrieved)
        return retrieved
