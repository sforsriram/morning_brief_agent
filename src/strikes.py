"""Option strike distance math.

For a short put, danger grows as price falls toward (and below) the
strike. For a short call, danger grows as price rises toward it.
Status bands are based on the percentage cushion between price and
strike on the safe side:

    cushion >= 10%   -> safe
    cushion >= 5%    -> watch
    cushion <  5%    -> danger  (includes in-the-money)
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

SAFE_CUSHION_PCT = 10.0
WATCH_CUSHION_PCT = 5.0


@dataclass
class StrikeStatus:
    ticker: str
    strike: float
    option_type: str  # "put" or "call"
    expiry: date | None
    price: float
    distance_dollars: float  # signed: price - strike
    cushion_pct: float  # positive = safe side, negative = in the money
    days_to_expiry: int | None
    status: str  # "safe" | "watch" | "danger"


def strike_status(
    ticker: str,
    price: float,
    strike: float,
    option_type: str,
    expiry: date | None = None,
    today: date | None = None,
) -> StrikeStatus:
    """Compute distance/cushion/status for one tracked strike."""
    option_type = option_type.lower()
    if option_type not in ("put", "call"):
        raise ValueError(f"option_type must be 'put' or 'call', got {option_type!r}")
    if strike <= 0:
        raise ValueError("strike must be positive")

    distance = price - strike
    # For a put, price above strike is the safe side.
    # For a call, price below strike is the safe side.
    cushion_dollars = distance if option_type == "put" else -distance
    cushion_pct = round(cushion_dollars / strike * 100, 2)

    if cushion_pct >= SAFE_CUSHION_PCT:
        status = "safe"
    elif cushion_pct >= WATCH_CUSHION_PCT:
        status = "watch"
    else:
        status = "danger"

    days = None
    if expiry is not None:
        days = (expiry - (today or date.today())).days

    return StrikeStatus(
        ticker=ticker.upper(),
        strike=strike,
        option_type=option_type,
        expiry=expiry,
        price=price,
        distance_dollars=round(distance, 2),
        cushion_pct=cushion_pct,
        days_to_expiry=days,
        status=status,
    )


def earnings_inside_expiry(
    earnings: date | None, expiry: date | None, today: date | None = None
) -> bool:
    """True if an earnings date falls between today and option expiry."""
    if earnings is None or expiry is None:
        return False
    return (today or date.today()) <= earnings <= expiry
