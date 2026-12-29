import os

from app.providers.mock import MockProvider
from app.providers.ollama import OllamaProvider


def get_model_provider():
    provider = os.getenv("AI_PROVIDER", "mock").lower()
    if provider == "mock":
        return MockProvider()
    if provider == "ollama":
        return OllamaProvider(
            base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"),
            model=os.getenv("OLLAMA_MODEL", "qwen3:4b"),
        )
    raise ValueError(f"Unsupported AI_PROVIDER: {provider}")
