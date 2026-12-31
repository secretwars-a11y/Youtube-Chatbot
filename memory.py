"""Conversational memory: remembers the most recent question/answer turns."""
from collections import deque


class ConversationMemory:
    def __init__(self, max_turns=6):
        # Older turns drop off automatically, which keeps prompts small
        self.turns = deque(maxlen=max_turns)

    def add(self, question, answer):
        self.turns.append((question, answer))

    def as_text(self):
        return "\n".join(f"User: {q}\nAssistant: {a}" for q, a in self.turns)
