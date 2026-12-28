"""Tests for Telegram delivery chunking and error handling (no network)."""

import pytest

from src.delivery import CHUNK_SIZE, DeliveryError, chunk_text, send_telegram


def test_short_text_is_one_chunk():
    assert chunk_text("hello\nworld") == ["hello\nworld"]


def test_long_text_splits_under_limit_on_lines():
    text = "\n".join(f"line {i} " + "x" * 90 for i in range(200))
    chunks = chunk_text(text)
    assert len(chunks) > 1
    assert all(len(c) <= CHUNK_SIZE for c in chunks)
    # Nothing lost: rejoining reproduces the original.
    assert "".join(chunks) == text


def test_single_overlong_line_is_hard_split():
    text = "y" * (CHUNK_SIZE * 2 + 10)
    chunks = chunk_text(text)
    assert all(len(c) <= CHUNK_SIZE for c in chunks)
    assert "".join(chunks) == text


def test_missing_credentials_raise_clear_error(monkeypatch):
    monkeypatch.delenv("TELEGRAM_BOT_TOKEN", raising=False)
    monkeypatch.delenv("TELEGRAM_CHAT_ID", raising=False)
    with pytest.raises(DeliveryError, match="TELEGRAM_BOT_TOKEN"):
        send_telegram("brief")


class FakeResponse:
    def __init__(self, status_code=200, text="{}"):
        self.status_code = status_code
        self.text = text


class FakeSession:
    def __init__(self, status_code=200):
        self.status_code = status_code
        self.calls = []

    def post(self, url, json, timeout):
        self.calls.append((url, json))
        return FakeResponse(self.status_code, "bad request")


def test_send_posts_each_chunk():
    session = FakeSession()
    text = "\n".join("z" * 100 for _ in range(100))
    sent = send_telegram(text, token="tok", chat_id="123", session=session)
    assert sent == len(session.calls) > 1
    assert all(call[1]["chat_id"] == "123" for call in session.calls)
    assert "bottok" in session.calls[0][0]


def test_api_error_raises_delivery_error():
    session = FakeSession(status_code=400)
    with pytest.raises(DeliveryError, match="400"):
        send_telegram("brief", token="tok", chat_id="123", session=session)
