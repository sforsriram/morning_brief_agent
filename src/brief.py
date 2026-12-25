"""Assemble the markdown brief from prices, headlines, and strikes."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date

from .news import Headline
from .prices import PriceSnapshot
from .strikes import StrikeStatus, earnings_inside_expiry

STATUS_ICON = {"safe": "🟢", "watch": "🟡", "danger": "🔴"}


@dataclass
class TickerBrief:
    ticker: str
    note: str = ""
    snapshot: PriceSnapshot | None = None
    headlines: list[Headline] = field(default_factory=list)
    strike: StrikeStatus | None = None


def _fmt_money(value: float | None) -> str:
    return f"${value:,.2f}" if value is not None else "n/a"


def _fmt_pct(value: float | None) -> str:
    if value is None:
        return "n/a"
    sign = "+" if value > 0 else ""
    return f"{sign}{value:.2f}%"


def structured_data_text(briefs: list[TickerBrief]) -> str:
    """Plain-text rendering of the data, fed to the LLM summarizer."""
    lines: list[str] = []
    for brief in briefs:
        snap = brief.snapshot
        if snap is None or snap.last_price is None:
            lines.append(f"{brief.ticker}: price data unavailable")
        else:
            lines.append(
                f"{brief.ticker}: {_fmt_money(snap.last_price)} "
                f"({_fmt_pct(snap.change_pct)} vs prior close), "
                f"52w range {_fmt_money(snap.week52_low)}-"
                f"{_fmt_money(snap.week52_high)}"
            )
        if snap is not None and snap.next_earnings is not None:
            lines.append(f"  next earnings: {snap.next_earnings.isoformat()}")
        if brief.strike is not None:
            s = brief.strike
            lines.append(
                f"  tracked {s.option_type} strike {_fmt_money(s.strike)}"
                + (f" exp {s.expiry.isoformat()}" if s.expiry else "")
                + f": cushion {s.cushion_pct:.1f}% ({s.status})"
                + (
                    f", {s.days_to_expiry} days to expiry"
                    if s.days_to_expiry is not None
                    else ""
                )
            )
        for headline in brief.headlines:
            lines.append(f"  headline: {headline.title}")
        if brief.note:
            lines.append(f"  note: {brief.note}")
    return "\n".join(lines)


def fallback_lines(briefs: list[TickerBrief]) -> list[str]:
    """One attention line per ticker for the no-LLM summary."""
    lines: list[str] = []
    for brief in briefs:
        snap = brief.snapshot
        if snap is None or snap.last_price is None:
            lines.append(f"{brief.ticker}: price data unavailable.")
            continue
        line = (
            f"{brief.ticker} {_fmt_money(snap.last_price)} "
            f"({_fmt_pct(snap.change_pct)})."
        )
        if brief.strike is not None:
            s = brief.strike
            line += (
                f" {s.option_type.capitalize()} strike "
                f"{_fmt_money(s.strike)}: {s.cushion_pct:.1f}% cushion "
                f"({s.status})."
            )
        lines.append(line)
    return lines


def render_brief(
    briefs: list[TickerBrief], summary: str, today: date | None = None
) -> str:
    """Render the full markdown brief."""
    today = today or date.today()
    out: list[str] = [
        f"# Morning Brief — {today.strftime('%A, %B %d, %Y')}",
        "",
        "## Summary",
        "",
        summary,
        "",
        "## Watchlist",
        "",
    ]

    for brief in briefs:
        snap = brief.snapshot
        out.append(f"### {brief.ticker}")
        if brief.note:
            out.append(f"_{brief.note}_")
            out.append("")

        if snap is None or snap.last_price is None:
            out.append("- Price data unavailable.")
        else:
            out.append(
                f"- Price: **{_fmt_money(snap.last_price)}** "
                f"({_fmt_pct(snap.change_pct)} vs prior close "
                f"{_fmt_money(snap.previous_close)})"
            )
            if snap.range_position_pct is not None:
                out.append(
                    f"- 52-week range: {_fmt_money(snap.week52_low)} – "
                    f"{_fmt_money(snap.week52_high)} "
                    f"(price at {snap.range_position_pct:.0f}% of range)"
                )
            if snap.next_earnings is not None:
                flag = ""
                if brief.strike is not None and earnings_inside_expiry(
                    snap.next_earnings, brief.strike.expiry, today
                ):
                    flag = " ⚠️ **inside option expiry**"
                out.append(
                    f"- Next earnings: {snap.next_earnings.isoformat()}{flag}"
                )

        if brief.strike is not None:
            s = brief.strike
            icon = STATUS_ICON.get(s.status, "")
            expiry_text = (
                f", expires {s.expiry.isoformat()} "
                f"({s.days_to_expiry} days)"
                if s.expiry is not None
                else ""
            )
            out.append(
                f"- Tracked {s.option_type} strike "
                f"**{_fmt_money(s.strike)}**{expiry_text}: "
                f"{icon} {s.status} — {s.cushion_pct:.1f}% cushion "
                f"({s.distance_dollars:+.2f} vs strike)"
            )

        if brief.headlines:
            out.append("- Headlines (last 24h):")
            for headline in brief.headlines:
                source = f" ({headline.source})" if headline.source else ""
                if headline.link:
                    out.append(f"  - [{headline.title}]({headline.link}){source}")
                else:
                    out.append(f"  - {headline.title}{source}")
        out.append("")

    out.append("---")
    out.append(
        "_Generated by morning_brief_agent. Public data only; "
        "not investment advice._"
    )
    out.append("")
    return "\n".join(out)
