"""Local smoke test that builds a RAG index using a fake embedder.

Run this script to validate chunking and FAISS integration without calling Azure/OpenAI.
"""
from __future__ import annotations

import numpy as np

from pathlib import Path
import sys
sys.path.append(str(Path(__file__).resolve().parents[1]))

from src.documents import DocumentStore
from src.rag import RAGIndex


class FakeEmbedder:
    def embed(self, texts):
        # return deterministic pseudo-random vectors based on text length
        vectors = []
        for t in texts:
            rng = np.random.RandomState(len(t))
            vec = rng.rand(128).astype("float32")
            vectors.append(vec)
        return np.vstack(vectors)


def main():
    store = DocumentStore("docs/policies")
    store.load()
    embedder = FakeEmbedder()
    index = RAGIndex(store, embedder, chunk_size=400, min_chunk_size=80)
    index.build()

    query = "What is the remote work policy?"
    results = index.search(query, top_k=3)
    print(f"Found {len(results)} chunks for query: {query}\n")
    for chunk, score in results:
        print("---")
        print(f"Document: {chunk.document.name} (score={score:.3f})")
        print(chunk.text[:400].strip())
        print()


if __name__ == "__main__":
    main()
