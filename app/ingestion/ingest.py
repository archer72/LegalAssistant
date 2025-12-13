# app/ingestion/ingest.py
import argparse
import os
import json
import faiss
import numpy as np
from app.utils.logger import get_logger
from app.ingestion.parse_documents import load_documents, chunk_documents
from app.embeddings.offline_embeddings import OfflineEmbeddings
from app.ingestion.metadata_extractor import extract_metadata

logger = get_logger("ingest")

def build_index(data_dir: str, index_dir: str, embedding_model: str, chunk_size: int, chunk_overlap: int):
    logger.info("Loading documents...")
    docs = load_documents(data_dir)
    logger.info(f"Loaded {len(docs)} documents. Chunking...")
    chunks = chunk_documents(docs, chunk_size=chunk_size, chunk_overlap=chunk_overlap)

    logger.info("Aggregating metadata per source...")
    # aggregate chunk texts per source for metadata extraction
    source_texts = {}
    for c in chunks:
        src = c["metadata"]["source"]
        source_texts.setdefault(src, []).append(c["text"])
    source_meta = {}
    for src, texts in source_texts.items():
        combined = "\n\n".join(texts)[:20000]
        source_meta[src] = extract_metadata(combined, source=src)

    logger.info(f"Loading embedding model: {embedding_model}")
    emb = OfflineEmbeddings(embedding_model)

    # prepare vectors and JSON docs
    texts = []
    docs_json = []
    for c in chunks:
        src = c["metadata"]["source"]
        meta = dict(c["metadata"])
        # merge extracted metadata
        em = source_meta.get(src, {})
        meta.update({
            "title": em.get("title"),
            "author": em.get("author"),
            "year": em.get("year"),
            "case_citations": em.get("case_citations", []),
            "legal_sections": em.get("legal_sections", []),
        })
        texts.append(c["text"])
        docs_json.append({"text": c["text"], "metadata": meta})

    logger.info(f"Encoding {len(texts)} chunks locally...")
    vectors = emb.embed_documents(texts)
    vectors = np.asarray(vectors, dtype="float32")
    dim = vectors.shape[1]

    index = faiss.IndexFlatL2(dim)
    index.add(vectors)

    os.makedirs(index_dir, exist_ok=True)
    faiss.write_index(index, os.path.join(index_dir, "faiss.index"))

    with open(os.path.join(index_dir, "docs.json"), "w", encoding="utf-8") as f:
        json.dump(docs_json, f, ensure_ascii=False, indent=2)

    logger.info(f"Index saved to {index_dir}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", required=True)
    parser.add_argument("--index-dir", required=True)
    parser.add_argument("--embedding-model", default="sentence-transformers/all-MiniLM-L6-v2")
    parser.add_argument("--chunk-size", type=int, default=800)
    parser.add_argument("--chunk-overlap", type=int, default=100)
    args = parser.parse_args()
    build_index(args.data_dir, args.index_dir, args.embedding_model, args.chunk_size, args.chunk_overlap)


