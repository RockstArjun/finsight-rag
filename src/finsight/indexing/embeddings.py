"""
Thin wrapper around the Ollama embedding model (bge-m3 by default).
Centralizing this means swapping embedding models later only touches one file,
not every retriever/agent that calls it.
"""

from langchain_ollama import OllamaEmbeddings


def get_embedder(model: str = "bge-m3", base_url: str = "http://localhost:11434"):
    return OllamaEmbeddings(model=model, base_url=base_url)
