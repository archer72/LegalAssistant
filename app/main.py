# app/main.py
import os
import uuid
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List, Optional
from app.utils.logger import get_logger
from app.retriever.retriever import Retriever
from app.llm.generator import Generator
from app.llm.cross_reference import CrossReference
from app.llm.judgement_summarizer import JudgmentSummarizer
from app.memory.memory import ConversationMemory

logger = get_logger("api")
app = FastAPI(title="Indian Law Query Assistant - Offline (CPU)")

INDEX_DIR = os.getenv("INDEX_DIR", "faiss_index")
EMBED_MODEL = os.getenv("EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2")
RERANKER_MODEL = os.getenv("RERANKER_MODEL", None)
LOCAL_LLM_PATH = os.getenv("LOCAL_LLM_PATH", None)

retriever = None
generator = None
cross_ref = None
summarizer = None
memory = ConversationMemory()

def init_retriever():
    global retriever
    if retriever is None:
        try:
            retriever = Retriever(INDEX_DIR, EMBED_MODEL, reranker_model=RERANKER_MODEL)
            logger.info("Retriever initialized.")
        except Exception as e:
            logger.error("Retriever init failed: %s", e)
            retriever = None

def init_llm():
    global generator, cross_ref, summarizer
    if not LOCAL_LLM_PATH:
        logger.warning("LOCAL_LLM_PATH not set — running without generator.")
        return
    if generator is None:
        try:
            generator = Generator(model_path=LOCAL_LLM_PATH)
            cross_ref = CrossReference(generator)
            summarizer = JudgmentSummarizer(generator)
            logger.info("Local LLM + cross-ref + summarizer loaded.")
        except Exception as e:
            logger.error("LLM load failed: %s", e)
            generator = None

@app.on_event("startup")
def startup_event():
    init_retriever()
    init_llm()

class QueryRequest(BaseModel):
    query: str
    conversation_id: Optional[str] = None
    top_k: Optional[int] = 8

class QueryResponse(BaseModel):
    answer: str
    sources: List[dict]
    conversation_id: str

@app.post("/query", response_model=QueryResponse)
async def query(req: QueryRequest):
    init_retriever()
    if retriever is None:
        raise HTTPException(status_code=500, detail="Retriever not initialized. Build index first.")
    conv_id = req.conversation_id or str(uuid.uuid4())
    # add user message to memory
    memory.add(conv_id, "user", req.query)
    try:
        docs = await retriever.retrieve(req.query, k=req.top_k)
        ctx = "\n\n".join(
            f"Source: {d.metadata.get('source')} (chunk {d.metadata.get('chunk')})\n"
            f"Title: {d.metadata.get('title')}\nYear: {d.metadata.get('year')}\n"
            f"Sections: {d.metadata.get('legal_sections')}\n"
            f"Cases: {d.metadata.get('case_citations')}\n"
            f"Content:\n{d.page_content[:1200]}"
            for d in docs
        )
        history_prompt = memory.build_history_prompt(conv_id, req.query)
        prompt = f"""
You are an expert Indian legal research assistant. Use only the retrieved context and the conversation history.

{history_prompt}

RETRIEVED CONTEXT:
{ctx}

USER QUESTION:
{req.query}

INSTRUCTIONS:
- Use ONLY the retrieved context.
- If missing info, say so explicitly.
- Provide legal analysis: Issue -> Statutes -> Case law -> Application -> Conclusion.
- Cite with [source:path#chunk]
"""
        if generator:
            answer = generator.generate(prompt)
        else:
            answer = ctx or "No relevant documents found."
        # add assistant to memory
        memory.add(conv_id, "assistant", answer)
        sources = [{"source": d.metadata.get("source"), "chunk": d.metadata.get("chunk")} for d in docs]
        return QueryResponse(answer=answer, sources=sources, conversation_id=conv_id)
    except Exception as e:
        logger.exception("Error processing query")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/cross-reference")
async def cross_reference(req: QueryRequest):
    init_retriever()
    init_llm()
    if retriever is None:
        raise HTTPException(status_code=500, detail="Retriever not initialized.")
    docs = await retriever.retrieve(req.query, k=req.top_k)
    if cross_ref is None:
        raise HTTPException(status_code=500, detail="CrossReference not available (LLM missing).")
    result = cross_ref.analyze(req.query, docs)
    return {"analysis": result}

class JudgmentText(BaseModel):
    text: str

@app.post("/summarize-judgment")
async def summarize_judgment(req: JudgmentText):
    init_llm()
    if summarizer is None:
        raise HTTPException(status_code=500, detail="Summarizer not available (LLM missing).")
    return {"summary": summarizer.summarize(req.text)}

