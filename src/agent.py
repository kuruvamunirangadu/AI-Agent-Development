from __future__ import annotations

import json
from typing import Dict, List, Optional, Sequence

from openai import AzureOpenAI, OpenAI

from .config import Settings, load_settings
from .tools import RetrievalAugmentedTool, ToolResult


SYSTEM_PROMPT = (
    "You are an internal policy assistant. "
    "Answer with concise, well-structured guidance. "
    "Include key points as bullet lists when useful and cite the document name if a tool is used."
)


class ChatAgent:
    """Agent that decides between direct answers and document-assisted responses."""

    def __init__(
        self,
        tool: RetrievalAugmentedTool,
        settings: Optional[Settings] = None,
        memory_limit: int = 6,
    ) -> None:
        self.tool = tool
        self.settings = settings or load_settings()
        self.memory_limit = memory_limit
        self.history: List[Dict[str, str]] = []
        self.client = self._build_client()

    def _build_client(self):
        azure = self.settings.azure
        if azure.endpoint and azure.api_key and azure.deployment:
            return AzureOpenAI(
                azure_endpoint=azure.endpoint,
                api_key=azure.api_key,
                api_version=azure.api_version,
            )

        openai_settings = self.settings.openai
        if not openai_settings.api_key:
            raise RuntimeError(
                "No API key configured. Set AZURE_OPENAI_* or OPENAI_API_KEY environment variables."
            )
        return OpenAI(api_key=openai_settings.api_key)

    def handle_with_context(self, query: str) -> tuple[str, List[ToolResult]]:
        """Process a user query and return the answer plus tool metadata."""
        decision = self._should_use_tool(query)
        tool_context = self._run_tool(query) if decision else []

        messages = self._build_messages(query, tool_context)
        response_text = self._call_llm(messages)

        self._remember_user(query)
        self._remember_assistant(response_text)

        return response_text, list(tool_context)

    def handle(self, query: str) -> str:
        """Backward-compatible wrapper returning only the answer."""
        response_text, _ = self.handle_with_context(query)
        return response_text

    def _should_use_tool(self, query: str) -> bool:
        keywords = {
            "policy",
            "guideline",
            "document",
            "procedure",
            "rule",
            "handbook",
            "faq",
            "support",
            "security",
            "remote",
            "time off",
            "pto",
            "leave",
            "escalation",
            "sso",
        }
        lower_query = query.lower()
        if any(keyword in lower_query for keyword in keywords):
            return True
        hints = {"how", "what", "when", "where", "who", "does", "can"}
        if any(lower_query.startswith(hint) for hint in hints):
            return True
        if any(f" {hint} " in lower_query for hint in hints):
            return True
        return False

    def _run_tool(self, query: str) -> List[ToolResult]:
        results = self.tool.run(query)
        return results

    def _build_messages(
        self,
        query: str,
        tool_results: Sequence[ToolResult],
    ) -> List[Dict[str, str]]:
        messages: List[Dict[str, str]] = [{"role": "system", "content": SYSTEM_PROMPT}]
        messages.extend(self.history[-self.memory_limit :])
        if tool_results:
            payload = [
                {
                    "name": result.name,
                    "score": round(result.score, 3),
                    "content": result.content,
                }
                for result in tool_results
            ]
            tool_message = json.dumps({"tool": "DocumentSearch", "results": payload}, indent=2)
            messages.append({"role": "assistant", "content": tool_message})
        messages.append({"role": "user", "content": query})
        return messages

    def _call_llm(self, messages: Sequence[Dict[str, str]]) -> str:
        azure = self.settings.azure
        kwargs = {
            "input": messages,
            "max_output_tokens": 800,
            "temperature": self.settings.temperature,
        }
        if isinstance(self.client, AzureOpenAI):
            response = self.client.responses.create(model=azure.deployment, **kwargs)
        else:
            response = self.client.responses.create(model=self.settings.openai.model, **kwargs)

        if not response.output:
            raise RuntimeError("LLM returned no output")
        return response.output_text

    def _remember_user(self, text: str) -> None:
        self.history.append({"role": "user", "content": text})
        self._trim_memory()

    def _remember_assistant(self, text: str) -> None:
        self.history.append({"role": "assistant", "content": text})
        self._trim_memory()

    def _trim_memory(self) -> None:
        excess = len(self.history) - self.memory_limit * 2
        if excess > 0:
            del self.history[0:excess]
