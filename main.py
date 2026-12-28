#!/usr/bin/env python3
"""Morning Brief Agent — pre-market watchlist brief.

Usage:
    python main.py                 # uses config.yaml (or the example)
    python main.py --config path   # uses a specific config file
    python main.py --no-llm        # skip the LLM, templated summary only
    python main.py --telegram      # also send the brief to Telegram

Writes briefs/YYYY-MM-DD.md and prints the brief to the terminal.
"""

from __future__ import annotations

import argparse
import sys
from datetime import date, datetime
from pathlib import Path

import yaml

from src.delivery import DeliveryError, send_telegram
from src.brief import (
    TickerBrief,
    fallback_lines,
    render_brief,
    structured_data_text,
)
from src.news import fetch_headlines
from src.prices import fetch_snapshot
from src.strikes import strike_status
from src.summarizer import summarize

ROOT = Path(__file__).resolve().parent


def load_config(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as handle:
        data = yaml.safe_load(handle) or {}
    watchlist = data.get("watchlist") or []
    if not watchlist:
        raise SystemExit(f"No watchlist entries found in {path}")
    return watchlist


def parse_expiry(value) -> date | None:
    if value is None:
        return None
    if isinstance(value, date):
        return value
    return datetime.strptime(str(value), "%Y-%m-%d").date()


def build_briefs(watchlist: list[dict]) -> list[TickerBrief]:
    briefs: list[TickerBrief] = []
    seen_tickers: set[str] = set()
    for entry in watchlist:
        ticker = str(entry["ticker"]).upper()
        snapshot = fetch_snapshot(ticker)
        # A ticker can appear twice (e.g. two option legs); only show
        # its headlines on the first entry so they don't repeat.
        headlines = [] if ticker in seen_tickers else fetch_headlines(ticker)
        seen_tickers.add(ticker)
        brief = TickerBrief(
            ticker=ticker,
            note=str(entry.get("note", "") or ""),
            snapshot=snapshot,
            headlines=headlines,
        )
        strike = entry.get("strike")
        if strike is not None and snapshot.last_price is not None:
            brief.strike = strike_status(
                ticker=ticker,
                price=snapshot.last_price,
                strike=float(strike),
                option_type=str(entry.get("type", "put")),
                expiry=parse_expiry(entry.get("expiry")),
            )
        briefs.append(brief)
    return briefs


def main(argv: list[str] | None = None) -> int:
    # Windows consoles default to cp1252 and crash printing emoji
    # status markers; force UTF-8 so the brief always prints.
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--config",
        type=Path,
        default=None,
        help="Watchlist YAML (default: config.yaml, else config.example.yaml)",
    )
    parser.add_argument(
        "--no-llm",
        action="store_true",
        help="Skip the LLM summary; use the templated fallback",
    )
    parser.add_argument(
        "--telegram",
        action="store_true",
        help="Also deliver the brief via Telegram "
        "(needs TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID in .env)",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=ROOT / "briefs",
        help="Directory for the dated markdown brief",
    )
    args = parser.parse_args(argv)

    try:
        from dotenv import load_dotenv

        load_dotenv(ROOT / ".env")
    except ImportError:
        pass

    config_path = args.config
    if config_path is None:
        personal = ROOT / "config.yaml"
        config_path = personal if personal.exists() else ROOT / "config.example.yaml"
    if not config_path.exists():
        print(f"Config not found: {config_path}", file=sys.stderr)
        return 1

    watchlist = load_config(config_path)
    briefs = build_briefs(watchlist)

    if args.no_llm:
        from src.summarizer import _templated_fallback

        summary = _templated_fallback(fallback_lines(briefs))
    else:
        summary = summarize(
            structured_data_text(briefs), fallback_lines(briefs)
        )

    markdown = render_brief(briefs, summary)

    args.output_dir.mkdir(parents=True, exist_ok=True)
    output_path = args.output_dir / f"{date.today().isoformat()}.md"
    output_path.write_text(markdown, encoding="utf-8")

    print(markdown)
    print(f"Saved to {output_path}", file=sys.stderr)

    if args.telegram:
        try:
            sent = send_telegram(markdown)
        except DeliveryError as exc:
            print(f"Telegram delivery failed: {exc}", file=sys.stderr)
            return 1
        print(f"Sent to Telegram ({sent} message(s)).", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
