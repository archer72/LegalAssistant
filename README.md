# Offline Indian Law Query Assistant - Full Code (CPU-only)

This repository is a fully offline, CPU-only RAG assistant with a FastAPI backend and Streamlit UI.
It uses sentence-transformers for embeddings, FAISS for vector search, and an optional local LLM for generation.

## Quick start (example)
1. Create venv and activate:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```
2. Install dependencies (online) or use offline wheels if you have them:
   ```bash
   pip install -r requirements_offline.txt
   ```
3. Put your documents into `data/` (txt, md, pdf).
4. Build index:
   ```bash
   python3 -m app.ingestion.ingest --data-dir ./data --index-dir ./faiss_index --embedding-model sentence-transformers/all-MiniLM-L6-v2
   ```
5. (Optional) download a local LLM and set LOCAL_LLM_PATH:
   ```bash
   export LOCAL_LLM_PATH=/path/to/local/model
   ```
6. Start backend:
   ```bash
   ./start_api.sh
   ```
7. In another terminal, start UI:
   ```bash
   ./start_ui.sh
   ```
