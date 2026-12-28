"""Delivery of the finished brief to the user's phone via Telegram.

Uses the Telegram Bot API directly (no extra dependency beyond requests).
Secrets come from the environment / .env and are never committed:

    TELEGRAM_BOT_TOKEN   token from @BotFather
    TELEGRAM_CHAT_ID     your numeric chat id (message the bot once, then
                         read it from getUpdates)

The brief is sent as plain text (no parse_mode, so markdown characters in
headlines can never break delivery) and split into chunks under Telegram's
4096-character message limit, breaking on line boundaries where possible.
"""

from __future__ import annotations

import os

import requests

TELEGRAM_LIMIT = 4096
# Leave headroom under the hard limit.
CHUNK_SIZE = 4000


class DeliveryError(RuntimeError):
    """Raised when the brief cannot be delivered."""


def chunk_text(text: str, size: int = CHUNK_SIZE) -> list[str]:
    """Split text into <=size chunks, preferring line boundaries."""
    if len(text) <= size:
        return [text]
    chunks: list[str] = []
    current = ""
    for line in text.splitlines(keepends=True):
        # A single line longer than the limit gets hard-split.
        while len(line) > size:
            if current:
                chunks.append(current)
                current = ""
            chunks.append(line[:size])
            line = line[size:]
        if len(current) + len(line) > size:
            chunks.append(current)
            current = line
        else:
            current += line
    if current:
        chunks.append(current)
    return [c for c in chunks if c.strip()]


def send_telegram(text: str, token: str | None = None,
                  chat_id: str | None = None,
                  session: requests.Session | None = None) -> int:
    """Send text to Telegram. Returns the number of messages sent.

    Raises DeliveryError with a human-readable message on missing
    credentials or a failed API call, so the caller can report it
    without losing the brief (which is already saved to disk).
    """
    token = token or os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = chat_id or os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    if not token or not chat_id:
        raise DeliveryError(
            "Telegram delivery needs TELEGRAM_BOT_TOKEN and "
            "TELEGRAM_CHAT_ID in .env (see .env.example)."
        )

    http = session or requests
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    sent = 0
    for chunk in chunk_text(text):
        try:
            response = http.post(
                url,
                json={"chat_id": chat_id, "text": chunk},
                timeout=30,
            )
        except requests.RequestException as exc:
            raise DeliveryError(f"Telegram request failed: {exc}") from exc
        if response.status_code != 200:
            raise DeliveryError(
                f"Telegram API returned {response.status_code}: "
                f"{response.text[:200]}"
            )
        sent += 1
    return sent
