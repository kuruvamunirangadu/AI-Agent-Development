from __future__ import annotations

from .agent import ChatAgent
from .documents import DocumentStore
from .embeddings import EmbeddingBackend
from .rag import RAGIndex
from .tools import RetrievalAugmentedTool


def main() -> None:
    store = DocumentStore("docs/policies")
    store.load()
    embedder = EmbeddingBackend()
    index = RAGIndex(store, embedder)
    index.build()
    tool = RetrievalAugmentedTool(index)
    agent = ChatAgent(tool)

    print("Policy Assistant ready. Type 'exit' to quit.\n")
    while True:
        try:
            query = input("User> ")
        except (EOFError, KeyboardInterrupt):
            print("\nExiting.")
            break

        if not query.strip():
            continue
        if query.strip().lower() in {"exit", "quit"}:
            print("Goodbye.")
            break

        try:
            answer = agent.handle(query)
        except Exception as exc:  # pragma: no cover - CLI fallback
            print(f"Error: {exc}")
            continue

        print(f"Agent> {answer}\n")


if __name__ == "__main__":
    main()
