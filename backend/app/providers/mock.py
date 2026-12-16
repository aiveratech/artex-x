class MockProvider:
    """Deterministic provider for local development and CI."""

    name = "mock"

    async def generate(self, prompt: str) -> str:
        del prompt
        return '{"status":"mock","summary":"Deterministic test response","claims":[]}'
