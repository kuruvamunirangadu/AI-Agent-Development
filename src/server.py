from __future__ import annotations

from typing import Dict, List, Optional

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from .agent import ChatAgent
from .documents import DocumentStore
from .embeddings import EmbeddingBackend
from .rag import RAGIndex
from .tools import RetrievalAugmentedTool, ToolResult


class AskRequest(BaseModel):
    query: str
    session_id: Optional[str] = None


class AskResponse(BaseModel):
    answer: str
    source: List[str]


def _build_agent_tooling() -> RetrievalAugmentedTool:
    store = DocumentStore("docs/policies")
    store.load()

    embedder = EmbeddingBackend()
    index = RAGIndex(store, embedder)
    index.build()

    return RetrievalAugmentedTool(index)


def _unique_sources(results: List[ToolResult]) -> List[str]:
    sources: List[str] = []
    seen: set[str] = set()
    for result in results:
        if result.name not in seen:
            seen.add(result.name)
            sources.append(result.name)
    return sources


def create_app() -> FastAPI:
    tool = _build_agent_tooling()
    default_agent = ChatAgent(tool)
    sessions: Dict[str, ChatAgent] = {}

    app = FastAPI(title="Policy Assistant API", version="1.0.0")

    def get_agent(session_id: Optional[str]) -> ChatAgent:
        if not session_id:
            return default_agent
        if session_id not in sessions:
            sessions[session_id] = ChatAgent(tool)
        return sessions[session_id]

    @app.post("/ask", response_model=AskResponse)
    async def ask(request: AskRequest) -> AskResponse:
        query = request.query.strip()
        if not query:
            raise HTTPException(status_code=400, detail="Query must not be empty.")

        agent = get_agent(request.session_id)
        answer, tool_results = agent.handle_with_context(query)
        sources = _unique_sources(tool_results)

        return AskResponse(answer=answer, source=sources)

    return app


app = create_app()
