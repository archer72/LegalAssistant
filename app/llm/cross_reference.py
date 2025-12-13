# app/llm/cross_reference.py
from app.llm.generator import Generator

class CrossReference:
    def __init__(self, generator: Generator):
        self.generator = generator

    def build_prompt(self, query, docs):
        context = "\n\n".join(
            f"[Source: {d.metadata.get('source')} | Chunk {d.metadata.get('chunk')}]\n"
            f"Title: {d.metadata.get('title')}\nYear: {d.metadata.get('year')}\n"
            f"Sections: {d.metadata.get('legal_sections')}\n"
            f"Cases: {d.metadata.get('case_citations')}\nContent:\n{d.page_content[:1500]}"
            for d in docs
        )
        return f"""
You are an expert Indian legal analysis engine.

USER QUERY:
{query}

CONTEXT DOCUMENTS:
{context}

TASK:
1) Identify and group legal sections (IPC, CrPC, CPC, Evidence Act, Constitution).
2) Identify case law and match to statutes/principles.
3) Cross-check whether chunks support or conflict.
4) Note missing information.
5) Produce structured findings and cite [source:path#chunk].
"""

    def analyze(self, query, docs):
        prompt = self.build_prompt(query, docs)
        return self.generator.generate(prompt)

