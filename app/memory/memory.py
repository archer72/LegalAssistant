

# app/memory/memory.py
from typing import List, Dict

class ConversationMemory:
    def __init__(self):
        self.store: Dict[str, List[Dict]] = {}

    def add(self, conv_id: str, role: str, content: str):
        if conv_id not in self.store:
            self.store[conv_id] = []
        self.store[conv_id].append({"role": role, "content": content})

    def get(self, conv_id: str):
        return self.store.get(conv_id, [])

    def build_history_prompt(self, conv_id: str, last_user_query: str) -> str:
        msgs = self.get(conv_id)
        formatted = "\n".join(f"{m['role'].upper()}: {m['content']}" for m in msgs[-8:])
        return f"""CONVERSATION HISTORY:
{formatted}

LATEST USER QUERY:
{last_user_query}

Answer consistently with prior discussion. Do not contradict earlier assistant responses unless correcting an error.
"""

