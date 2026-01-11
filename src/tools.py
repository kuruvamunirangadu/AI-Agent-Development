from __future__ import annotations

from dataclasses import dataclass
from typing import List

from .rag import Chunk, RAGIndex


@dataclass
class ToolResult:
    name: str
    content: str
    score: float


class RetrievalAugmentedTool:
    """Retrieve relevant chunks from the FAISS index."""

    def __init__(self, index: RAGIndex) -> None:
        self.index = index

    def run(self, query: str, *, top_k: int = 3) -> List[ToolResult]:
        matches = self.index.search(query, top_k=top_k)
        results: List[ToolResult] = []
        for chunk, score in matches:
            snippet = self._format_chunk(chunk, score)
            results.append(ToolResult(name=chunk.document.name, content=snippet, score=score))
        return results

    def _format_chunk(self, chunk: Chunk, score: float) -> str:
        header = (
            f"Document: {chunk.document.name}\n"
            f"Path: {chunk.document.path}\n"
            f"Relevance: {score:.3f}\n\n"
        )
        return header + chunk.text
