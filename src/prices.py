"""Price and earnings data via yfinance (free, no API key).

Every function degrades gracefully: on any failure it returns None /
empty values instead of raising, so the brief can still be generated
with whatever data is available.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime


@dataclass
class PriceSnapshot:
    ticker: str
    last_price: float | None = None
    previous_close: float | None = None
    change_pct: float | None = None
    week52_low: float | None = None
    week52_high: float | None = None
    next_earnings: date | None = None
    error: str | None = None

    @property
    def range_position_pct(self) -> float | None:
        """Where the price sits in its 52-week range, 0 (low) to 100 (high)."""
        if (
            self.last_price is None
            or self.week52_low is None
            or self.week52_high is None
            or self.week52_high <= self.week52_low
        ):
            return None
        pos = (self.last_price - self.week52_low) / (
            self.week52_high - self.week52_low
        )
        return round(pos * 100, 1)


def _to_date(value) -> date | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    try:
        return datetime.fromisoformat(str(value)).date()
    except ValueError:
        return None


def fetch_snapshot(ticker: str) -> PriceSnapshot:
    """Fetch last price, previous close, 52-week range, next earnings."""
    snap = PriceSnapshot(ticker=ticker.upper())
    try:
        import yfinance as yf

        stock = yf.Ticker(ticker)
        info = stock.fast_info

        snap.last_price = _safe_float(getattr(info, "last_price", None))
        snap.previous_close = _safe_float(
            getattr(info, "previous_close", None)
        )
        snap.week52_low = _safe_float(getattr(info, "year_low", None))
        snap.week52_high = _safe_float(getattr(info, "year_high", None))

        if snap.last_price is not None and snap.previous_close:
            snap.change_pct = round(
                (snap.last_price - snap.previous_close)
                / snap.previous_close
                * 100,
                2,
            )

        snap.next_earnings = _fetch_next_earnings(stock)
    except Exception as exc:  # network, parsing, rate limit, ...
        snap.error = f"price data unavailable ({type(exc).__name__})"
    return snap


def _fetch_next_earnings(stock) -> date | None:
    """Best-effort next earnings date; None if unknown."""
    try:
        calendar = stock.calendar
        if isinstance(calendar, dict):
            dates = calendar.get("Earnings Date") or []
            for value in dates:
                parsed = _to_date(value)
                if parsed is not None:
                    return parsed
    except Exception:
        pass
    return None


def _safe_float(value) -> float | None:
    try:
        if value is None:
            return None
        result = float(value)
        return result if result == result else None  # reject NaN
    except (TypeError, ValueError):
        return None
