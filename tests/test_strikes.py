from datetime import date

import pytest

from src.strikes import earnings_inside_expiry, strike_status

TODAY = date(2026, 12, 25)


def test_put_safe_when_price_well_above_strike():
    result = strike_status("NVDA", 180.0, 150.0, "put", date(2027, 1, 29), TODAY)
    assert result.status == "safe"
    assert result.cushion_pct == 20.0
    assert result.distance_dollars == 30.0
    assert result.days_to_expiry == 35


def test_put_watch_band():
    result = strike_status("NVDA", 160.5, 150.0, "put", today=TODAY)
    assert result.status == "watch"
    assert result.cushion_pct == 7.0


def test_put_danger_when_close_or_in_the_money():
    close = strike_status("NVDA", 153.0, 150.0, "put", today=TODAY)
    assert close.status == "danger"
    itm = strike_status("NVDA", 140.0, 150.0, "put", today=TODAY)
    assert itm.status == "danger"
    assert itm.cushion_pct < 0


def test_call_cushion_is_below_strike():
    safe = strike_status("AAPL", 230.0, 260.0, "call", today=TODAY)
    assert safe.status == "safe"
    assert safe.cushion_pct > 10
    itm = strike_status("AAPL", 270.0, 260.0, "call", today=TODAY)
    assert itm.status == "danger"
    assert itm.cushion_pct < 0


def test_invalid_option_type_raises():
    with pytest.raises(ValueError):
        strike_status("NVDA", 180.0, 150.0, "straddle", today=TODAY)


def test_earnings_inside_expiry():
    expiry = date(2027, 1, 29)
    assert earnings_inside_expiry(date(2027, 1, 27), expiry, TODAY)
    assert not earnings_inside_expiry(date(2027, 2, 11), expiry, TODAY)
    assert not earnings_inside_expiry(None, expiry, TODAY)
    assert not earnings_inside_expiry(date(2027, 1, 27), None, TODAY)
