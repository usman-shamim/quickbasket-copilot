from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from copilot import config


def test_K4_pinecone_check_reads_configured_index_offline(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(config, "_env", lambda: {"PINECONE_API_KEY": "fake-key", "PINECONE_INDEX": "custom"})
    client = Mock()
    client.index.return_value.describe_index_stats.return_value = SimpleNamespace(
        dimension=1024, total_vector_count=0
    )
    constructor = Mock(return_value=client)
    monkeypatch.setattr(config, "Pinecone", constructor)

    assert config.main(["pinecone"]) == 0
    constructor.assert_called_once_with(api_key="fake-key")
    client.index.assert_called_once_with(name="custom")
    output = capsys.readouterr().out
    assert "1024" in output
    assert "fake-key" not in output


def test_K4_embedding_settings_are_validated(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(config, "_env", lambda: {
        "EMBEDDING_MODEL": "llama-text-embed-v2", "EMBEDDING_DIM": "1024",
    })

    assert config.embedding_model() == "llama-text-embed-v2"
    assert config.embedding_dim() == 1024

    monkeypatch.setattr(config, "_env", lambda: {"EMBEDDING_DIM": "768"})
    with pytest.raises(ValueError, match="EMBEDDING_DIM"):
        config.embedding_dim()


def test_K4_pinecone_requires_key_without_reading_dotenv(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(config, "_env", lambda: {})
    with pytest.raises(RuntimeError, match="PINECONE_API_KEY is missing"):
        config.get_vector_client()
