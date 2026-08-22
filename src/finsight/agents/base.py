"""
Shared base for every LLM-powered agent: loads its prompt from
configs/prompts/<agent>.yaml, binds the Ollama chat model, and exposes a
single `run(state: dict) -> dict` method matching the LangGraph node
signature (partial state update in, partial state update out).
"""

from abc import ABC, abstractmethod


class BaseAgent(ABC):
    def __init__(self, llm, prompt_config: dict):
        self.llm = llm
        self.prompt_config = prompt_config

    @abstractmethod
    def run(self, state: dict) -> dict:
        """Read what it needs from `state`, return only the keys it updates."""
        raise NotImplementedError
