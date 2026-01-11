"""Top-level package exports for the Policy Assistant.

Expose commonly used classes for convenient imports like
`from src import ChatAgent`.
"""

from .agent import ChatAgent
from .documents import DocumentStore
from .embeddings import EmbeddingBackend
from .rag import RAGIndex
from .tools import RetrievalAugmentedTool

__all__ = [
	"ChatAgent",
	"DocumentStore",
	"EmbeddingBackend",
	"RAGIndex",
	"RetrievalAugmentedTool",
]

__version__ = "0.1.0"

