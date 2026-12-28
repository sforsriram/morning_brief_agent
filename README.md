# Morning Brief Agent

A pre-market brief generator for a personal stock watchlist. Before the
open, it pulls prices, overnight headlines, and upcoming earnings for the
tickers you define, checks how close price is to any option strikes you
track, and writes a one-page markdown brief with an LLM-written summary.

Built to run **locally and free**: market data comes from public sources
(yfinance + Yahoo Finance RSS, no API keys), and the summary defaults to a
local [Ollama](https://ollama.com) model, so nothing leaves your machine.

## What the brief looks like

```markdown
# Morning Brief — Friday, December 25, 2026

## Summary

- SPY $740.23 (+0.66%).
- NVDA $141.83 (+0.67%). Put strike $150.00: -5.5% cushion (danger).
- AAPL $345.67 (+0.90%). Call strike $380.00: 9.0% cushion (watch).
- MSFT $466.63 (+1.16%).

## Watchlist

### NVDA
_Sample cash-secured put_

- Price: **$141.83** (+0.67% vs prior close $140.88)
- 52-week range: $118.25 – $243.37 (price at 19% of range)
- Next earnings: 2027-02-24
- Tracked put strike **$150.00**, expires 2027-01-29 (35 days):
  🔴 danger — -5.5% cushion (-8.17 vs strike)
- Headlines (last 24h): ...
```

Full sample: [examples/sample_brief.md](examples/sample_brief.md)

## Features

- **Watchlist config** — tickers with optional option strike, expiry,
  put/call, and a note. Your real config (`config.yaml`) is gitignored;
  only the sample config is committed.
- **Prices** — last price vs prior close, 52-week range position
  (yfinance).
- **Headlines** — last 24 hours per ticker from Yahoo Finance RSS,
  deduplicated, capped at 3 per ticker.
- **Earnings** — next earnings date, flagged when it falls inside a
  tracked option's expiry.
- **Strike tracking** — cushion between price and strike in % and $,
  days to expiry, and a safe / watch / danger status
  (≥10% cushion = safe, ≥5% = watch, below that = danger).
- **LLM summary, pluggable** — local Ollama by default
  (`qwen3.5:4b` at `http://localhost:11434`), any OpenAI-compatible API
  if you set a key, and a templated fallback if no LLM is reachable.
  The brief never crashes because a model is offline.
- **Telegram delivery** — `python main.py --telegram` sends the brief
  to your phone via a Telegram bot (token + chat id in `.env`, see
  `.env.example`). Plain text, auto-split under Telegram's message limit.
- **Graceful degradation** — if a data source fails for one ticker, the
  rest of the brief still generates.

## Setup

```bash
git clone https://github.com/sforsriram/morning_brief_agent.git
cd morning_brief_agent
pip install -r requirements.txt
```

Then copy `config.example.yaml` to `config.yaml`, edit in your tickers,
and run:

```bash
python main.py
```

The brief prints to the terminal and is saved to `briefs/YYYY-MM-DD.md`.

### Optional: local LLM summary

Install [Ollama](https://ollama.com/download), pull a small model, and
the summary is written locally:

```bash
ollama pull qwen3.5:4b
python main.py
```

No Ollama? The brief still works with a templated summary, or set an
OpenAI-compatible API key in `.env` (see `.env.example`). Use
`python main.py --no-llm` to skip the LLM entirely.

## Project layout

```
morning_brief_agent/
├── main.py               # CLI entry point
├── config.example.yaml   # sample watchlist (copy to config.yaml)
├── src/
│   ├── prices.py         # yfinance prices + earnings
│   ├── news.py           # Yahoo RSS headlines + dedupe
│   ├── strikes.py        # strike cushion / status math
│   ├── summarizer.py     # Ollama / API / templated fallback
│   ├── delivery.py       # Telegram delivery
│   └── brief.py          # markdown assembly
├── tests/                # pytest: strike math, dedupe, formatting
└── examples/
    └── sample_brief.md   # real sample output
```

## Tests

```bash
pip install pytest
python -m pytest tests/ -q
```

## Roadmap

- Delivery: email / WhatsApp (Telegram done)
- Scheduling: run automatically before market open
- Options chain data: Greeks and implied volatility for tracked strikes
- Charts: price vs strike sparkline in the brief

## Disclaimer

Public, read-only market data for personal research. Not investment
advice, and not connected to any broker.
