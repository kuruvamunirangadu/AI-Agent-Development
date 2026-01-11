from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, List, Sequence, Tuple

import faiss
import numpy as np

from .documents import Document, DocumentStore
from .embeddings import EmbeddingBackend


@dataclass
class Chunk:
    document: Document
    text: str


class RAGIndex:
    """FAISS-backed vector index for document chunks."""

    def __init__(
        self,
        store: DocumentStore,
        embedder: EmbeddingBackend,
        *,
        chunk_size: int = 600,
        min_chunk_size: int = 120,
    ) -> None:
        self.store = store
        self.embedder = embedder
        self.chunk_size = chunk_size
        self.min_chunk_size = min_chunk_size
        self.index: faiss.Index | None = None
        self._chunks: List[Chunk] = []
        self._dimension: int | None = None

    def build(self) -> None:
        documents = self.store.documents
        if not documents:
            self.index = None
            self._chunks = []
            return

        chunks = list(self._generate_chunks(documents))
        if not chunks:
            self.index = None
            self._chunks = []
            return

        texts = [chunk.text for chunk in chunks]
        vectors = self.embedder.embed(texts)
        if vectors.size == 0:
            self.index = None
            self._chunks = []
            return

        vectors = np.asarray(vectors, dtype="float32")
        faiss.normalize_L2(vectors)

        dimension = vectors.shape[1]
        index = faiss.IndexFlatIP(dimension)
        index.add(vectors)

        self.index = index
        self._chunks = chunks
        self._dimension = dimension

    def search(self, query: str, *, top_k: int = 3) -> List[Tuple[Chunk, float]]:
        if not query.strip():
            return []
        if self.index is None or not self._chunks:
            return []

        query_vector = self.embedder.embed([query])
        if query_vector.size == 0:
            return []

        query_vector = np.asarray(query_vector, dtype="float32")
        faiss.normalize_L2(query_vector)

        k = min(top_k, len(self._chunks))
        scores, indices = self.index.search(query_vector, k)
        results: List[Tuple[Chunk, float]] = []
        for idx, score in zip(indices[0], scores[0]):
            if idx < 0 or idx >= len(self._chunks):
                continue
            results.append((self._chunks[idx], float(score)))
        return results

    def _generate_chunks(self, documents: Sequence[Document]) -> Iterable[Chunk]:
        for document in documents:
            for text in _chunk_text(document.content, self.chunk_size, self.min_chunk_size):
                yield Chunk(document=document, text=text)


def _chunk_text(content: str, chunk_size: int, min_chunk_size: int) -> Iterable[str]:
    paragraphs = [p.strip() for p in content.split("\n\n") if p.strip()]
    if not paragraphs:
        stripped = content.strip()
        if stripped:
            yield stripped[:chunk_size]
        return

    buffer: List[str] = []
    buffer_len = 0
    emitted = False
    for paragraph in paragraphs:
        paragraph_len = len(paragraph)
        if buffer and buffer_len + paragraph_len > chunk_size:
            combined = "\n\n".join(buffer)
            if len(combined) >= min_chunk_size or not emitted:
                yield combined
                emitted = True
            buffer = []
            buffer_len = 0

        buffer.append(paragraph)
        buffer_len += paragraph_len

    if buffer:
        combined = "\n\n".join(buffer)
        if len(combined) >= min_chunk_size or not emitted:
            yield combined
    return