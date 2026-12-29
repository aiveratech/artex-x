from typing import Protocol


class ModelProvider(Protocol):
    """Minimal interface shared by local and deterministic model providers."""

    name: str

    async def generate(self, prompt: str) -> str:
        """Generate text for a bounded, application-authored prompt."""
        ...
