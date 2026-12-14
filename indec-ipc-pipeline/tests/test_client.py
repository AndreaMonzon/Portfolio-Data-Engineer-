"""Tests para src.client."""

import pytest

from src.client import IndecClient


def test_client_sin_token(monkeypatch):
    monkeypatch.delenv("INDEC_API_TOKEN", raising=False)
    with pytest.raises(ValueError, match="INDEC_API_TOKEN"):
        IndecClient()


def test_client_con_token(monkeypatch):
    monkeypatch.setenv("INDEC_API_TOKEN", "token_falso")
    client = IndecClient()
    assert "Authorization" in client.session.headers
    assert client.session.headers["Authorization"] == "Bearer token_falso"