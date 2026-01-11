from __future__ import annotations

import math
import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, List, Tuple


_TOKEN_PATTERN = re.compile(r"[a-zA-Z0-9']+")


@dataclass
class Document:
    name: str
    path: Path
    content: str
    tokens: List[str]


class DocumentStore:
    """Load and search plain-text documents using a lightweight TF-IDF scorer."""

    def __init__(self, root: str | os.PathLike[str]) -> None:
        self.root = Path(root)
        self.documents: List[Document] = []
        self._idf: dict[str, float] = {}

    def load(self, extensions: Iterable[str] = (".txt",)) -> None:
        """Scan the root directory for supported documents."""
        if not self.root.exists():
            raise FileNotFoundError(f"Document directory not found: {self.root}")

        docs: List[Document] = []
        for path in self.root.rglob("*"):
            if path.suffix.lower() not in extensions or not path.is_file():
                continue
            content = path.read_text(encoding="utf-8")
            tokens = _tokenize(content)
            docs.append(Document(name=path.stem, path=path, content=content, tokens=tokens))

        self.documents = docs
        self._idf = _compute_idf(docs)

    def search(self, query: str, *, top_k: int = 2, min_score: float = 0.05) -> List[Tuple[Document, float]]:
        """Return the top matching documents for a query."""
        if not self.documents:
            return []

        query_tokens = _tokenize(query)
        if not query_tokens:
            return []

        scores: List[Tuple[Document, float]] = []
        for doc in self.documents:
            score = _tf_idf_score(doc.tokens, query_tokens, self._idf)
            if score >= min_score:
                scores.append((doc, score))

        scores.sort(key=lambda item: item[1], reverse=True)
        return scores[:top_k]

    @staticmethod
    def best_snippet(content: str, query: str, window: int = 3) -> str:
        """Return a short snippet around the first query match."""
        paragraphs = [p.strip() for p in content.split("\n\n") if p.strip()]
        if not paragraphs:
            return content.strip()

        query_lower = query.lower()
        for index, paragraph in enumerate(paragraphs):
            if query_lower in paragraph.lower():
                start = max(0, index - 1)
                end = min(len(paragraphs), index + window)
                return "\n\n".join(paragraphs[start:end])

        return paragraphs[0]


def _tokenize(text: str) -> List[str]:
    return [match.group(0).lower() for match in _TOKEN_PATTERN.finditer(text)]


def _compute_idf(documents: List[Document]) -> dict[str, float]:
    doc_count = len(documents)
    doc_freq: dict[str, int] = {}
    for doc in documents:
        seen: set[str] = set()
        for token in doc.tokens:
            if token in seen:
                continue
            seen.add(token)
            doc_freq[token] = doc_freq.get(token, 0) + 1

    idf: dict[str, float] = {}
    for token, freq in doc_freq.items():
        idf[token] = math.log(1 + doc_count / (1 + freq)) + 1
    return idf


def _tf_idf_score(document_tokens: List[str], query_tokens: List[str], idf: dict[str, float]) -> float:
    if not document_tokens or not query_tokens:
        return 0.0

    doc_tf: dict[str, int] = {}
    for token in document_tokens:
        doc_tf[token] = doc_tf.get(token, 0) + 1

    score = 0.0
    for token in query_tokens:
        tf = doc_tf.get(token, 0)
        score += tf * idf.get(token, 0.0)
    return score / len(document_tokens)
