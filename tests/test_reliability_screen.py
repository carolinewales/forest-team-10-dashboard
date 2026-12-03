"""Issue #16: the Race day screen's reliability section (AC-6, AC-8).

The screen tests drive the real app and read what a viewer sees. The figures come from
metrics.mechanical_rates; test_mechanical.py reconciles them, counts included
(91 of 370, 15 of 476, 5 of 240).
"""

from tests.test_saturday_screen import open_app, tile


def open_race_day(first, last):
    """The Race day screen with its season slider set to first-last."""
    at = open_app()
    # shortcut: AppTest.switch_page only opens file-based pages, and ours are functions,
    # so pick the page from the app's own menu through Streamlit-private attributes.
    pages = {p["page_name"]: page_hash for page_hash, p in at._registered_pages.items()}
    assert "Race day" in pages, f"no Race day screen in the menu, only {sorted(pages)}"
    at._page_hash = pages["Race day"]
    at.run()
    assert not at.exception, at.exception
    at.slider(key="race_day_seasons").set_value((first, last)).run()
    assert not at.exception, at.exception
    assert [t.value for t in at.title] == ["Race day"]
    return at


def test_ac6_reliability_screen(engine):
    at = open_race_day(2000, 2025)
    # The opening takeaway gives both ends of the range.
    takeaway = at.markdown[0].value
    assert "24.6% (2000)" in takeaway
    assert "3.2% (2025)" in takeaway
    # The tile shows the latest season against the first one in the range.
    assert tile(at, "Mechanical retirement rate") == "3.2%"
    delta = next(m.delta for m in at.metric if m.label == "Mechanical retirement rate")
    assert delta == f"-{91 / 370 - 15 / 476:.1%} vs 2000"
    # 2a's headline states the latest rate.
    assert any("Mechanical retirements" in h.value and "3.2%" in h.value for h in at.subheader)


def test_ac8_reliability_screen(engine):
    at = open_race_day(2025, 2025)
    assert tile(at, "Top-10 starters' mechanical rate") == "2.1%"
    # 2b's headline states the same rate.
    assert any("Top-10 starters" in h.value and "2.1%" in h.value for h in at.subheader)
