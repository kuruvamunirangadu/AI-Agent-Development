import os
from dataclasses import dataclass
from typing import Optional

from dotenv import load_dotenv


load_dotenv()


@dataclass
class AzureOpenAISettings:
    endpoint: Optional[str] = None
    api_key: Optional[str] = None
    deployment: Optional[str] = None
    api_version: str = "2024-02-15-preview"
    embedding_deployment: Optional[str] = None


@dataclass
class OpenAISettings:
    api_key: Optional[str] = None
    model: str = "gpt-4o-mini"
    embedding_model: str = "text-embedding-3-small"


@dataclass
class Settings:
    azure: AzureOpenAISettings
    openai: OpenAISettings
    temperature: float = 0.2


def load_settings() -> Settings:
    """Load configuration from environment variables."""
    azure = AzureOpenAISettings(
        endpoint=os.getenv("AZURE_OPENAI_ENDPOINT"),
        api_key=os.getenv("AZURE_OPENAI_API_KEY"),
        deployment=os.getenv("AZURE_OPENAI_DEPLOYMENT_NAME"),
        api_version=os.getenv("AZURE_OPENAI_API_VERSION", "2024-02-15-preview"),
        embedding_deployment=os.getenv("AZURE_OPENAI_EMBEDDING_DEPLOYMENT"),
    )

    openai_settings = OpenAISettings(
        api_key=os.getenv("OPENAI_API_KEY"),
        model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
        embedding_model=os.getenv("OPENAI_EMBEDDING_MODEL", "text-embedding-3-small"),
    )

    return Settings(
        azure=azure,
        openai=openai_settings,
        temperature=float(os.getenv("AGENT_TEMPERATURE", "0.2")),
    )
