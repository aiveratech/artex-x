import asyncio

import pytest

from app.providers.factory import get_model_provider
from app.providers.mock import MockProvider


def test_mock_provider_is_deterministic() -> None:
    provider = MockProvider()

    first = asyncio.run(provider.generate("safe test prompt"))
    second = asyncio.run(provider.generate("safe test prompt"))

    assert first == second
    assert '"status":"mock"' in first


def test_factory_defaults_to_mock(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("AI_PROVIDER", raising=False)

    assert get_model_provider().name == "mock"


def test_factory_rejects_unknown_provider(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AI_PROVIDER", "unknown")

    with pytest.raises(ValueError, match="Unsupported AI_PROVIDER"):
        get_model_provider()
