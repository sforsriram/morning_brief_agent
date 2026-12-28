from datetime import date

from src.brief import TickerBrief, fallback_lines, render_brief
from src.news import Headline
from src.prices import PriceSnapshot
from src.strikes import strike_status

TODAY = date(2026, 12, 25)


def _sample_brief() -> TickerBrief:
    snapshot = PriceSnapshot(
        ticker="NVDA",
        last_price=180.0,
        previous_close=175.0,
        change_pct=2.86,
        week52_low=100.0,
        week52_high=200.0,
        next_earnings=date(2027, 1, 27),
    )
    return TickerBrief(
        ticker="NVDA",
        note="Sample put",
        snapshot=snapshot,
        headlines=[Headline(title="Nvidia update", link="https://example.com")],
        strike=strike_status(
            "NVDA", 180.0, 150.0, "put", date(2027, 1, 29), TODAY
        ),
    )


def test_render_brief_contains_key_sections():
    markdown = render_brief([_sample_brief()], "Summary text.", TODAY)
    assert "# Morning Brief — Friday, December 25, 2026" in markdown
    assert "Summary text." in markdown
    assert "### NVDA" in markdown
    assert "$180.00" in markdown
    assert "inside option expiry" in markdown
    assert "Nvidia update" in markdown
    assert "https://example.com" not in markdown
    assert "not investment advice" in markdown


def test_render_brief_handles_missing_data():
    brief = TickerBrief(ticker="ZZZZ", snapshot=PriceSnapshot(ticker="ZZZZ"))
    markdown = render_brief([brief], "No data.", TODAY)
    assert "Price data unavailable." in markdown


def test_fallback_lines():
    lines = fallback_lines([_sample_brief()])
    assert len(lines) == 1
    assert "NVDA $180.00 (+2.86%)" in lines[0]
    assert "safe" in lines[0]


def test_range_position():
    snapshot = PriceSnapshot(
        ticker="NVDA", last_price=180.0, week52_low=100.0, week52_high=200.0
    )
    assert snapshot.range_position_pct == 80.0
