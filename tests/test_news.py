from src.news import Headline, dedupe_headlines


def _headline(title: str) -> Headline:
    return Headline(title=title, link="https://example.com")


def test_dedupe_removes_near_identical_titles():
    headlines = [
        _headline("Nvidia shares jump after earnings beat"),
        _headline("Nvidia shares jump after earnings beat!"),
        _headline("Fed signals rate cut in January"),
    ]
    result = dedupe_headlines(headlines)
    assert [h.title for h in result] == [
        "Nvidia shares jump after earnings beat",
        "Fed signals rate cut in January",
    ]


def test_dedupe_keeps_distinct_titles():
    headlines = [
        _headline("Apple unveils new iPhone"),
        _headline("Apple services revenue hits record"),
    ]
    assert len(dedupe_headlines(headlines)) == 2


def test_dedupe_drops_empty_titles():
    assert dedupe_headlines([_headline(""), _headline("  ")]) == []
