from app.llm.generator import Generator

class JudgmentSummarizer:

    def __init__(self, generator: Generator):
        self.generator = generator

    def summarize(self, text: str):
        prompt = f"""
You are a Supreme Court judgment summarization expert.

Summarize the following judgment into structured bullet points:

JUDGMENT TEXT:
{text[:8000]}

REQUIRED OUTPUT:
- **Brief Facts** (2–3 sentences)
- **Issues Before Court**
- **Holding / Ratio Decidendi**
- **Key Legal Principles**
- **Statutes / Sections Applied**
- **Orders / Final Directions**
"""

        return self.generator.generate(prompt)
