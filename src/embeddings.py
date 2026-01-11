from __future__ import annotations

from typing import List, Sequence

import numpy as np
from openai import AzureOpenAI, OpenAI

from .config import Settings, load_settings


class EmbeddingBackend:
    """Wrapper around Azure OpenAI / OpenAI embedding endpoints."""

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or load_settings()
        self.client = self._build_client()

    def _build_client(self):
        azure = self.settings.azure
        if azure.endpoint and azure.api_key and (azure.embedding_deployment or azure.deployment):
            return AzureOpenAI(
                azure_endpoint=azure.endpoint,
                api_key=azure.api_key,
                api_version=azure.api_version,
            )

        openai_settings = self.settings.openai
        if not openai_settings.api_key:
            raise RuntimeError(
                "Embedding backend requires AZURE_OPENAI_* or OPENAI_API_KEY environment variables."
            )
        return OpenAI(api_key=openai_settings.api_key)

    def embed(self, texts: Sequence[str]) -> np.ndarray:
        if not texts:
            return np.zeros((0, 0), dtype="float32")

        azure = self.settings.azure
        if isinstance(self.client, AzureOpenAI):
            model = azure.embedding_deployment or azure.deployment
            if not model:
                raise RuntimeError("No Azure embedding deployment configured.")
            response = self.client.embeddings.create(model=model, input=list(texts))
        else:
            response = self.client.embeddings.create(
                model=self.settings.openai.embedding_model,
                input=list(texts),
            )

        vectors: List[List[float]] = [record.embedding for record in response.data]
        return np.asarray(vectors, dtype="float32")
