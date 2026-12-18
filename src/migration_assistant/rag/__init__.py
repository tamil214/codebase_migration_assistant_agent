"""Retrieval-augmented generation over the Migration Assistant corpus.

Chunking, embedding, vector storage (Chroma), and the retrieve-augment-
generate loop behind ``POST /ask``.
"""

from migration_assistant.rag.chunking import Chunk, chunk_corpus, chunk_document
from migration_assistant.rag.pipeline import AskResult, RAGPipeline
from migration_assistant.rag.store import SearchResult, VectorStore

__all__ = [
    "AskResult",
    "Chunk",
    "RAGPipeline",
    "SearchResult",
    "VectorStore",
    "chunk_corpus",
    "chunk_document",
]
