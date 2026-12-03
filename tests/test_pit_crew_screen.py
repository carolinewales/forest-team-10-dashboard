"""Issue #17: the Race day screen's pit crew section (AC-9, AC-11).

The screen tests drive the real app with the seasons set to 2025-2025 and read what a viewer
sees: headlines, the tile, and the points and bars of the two charts. The figures come from
metrics.team_pit_stops and metrics.places_gained_by_stop_speed; test_pit_stops.py and
test_places_gained.py reconcile them.
"""

import base64
import json

import numpy as np
import pytest

from tests.test_reliability_screen import open_race_day
from tests.test_saturday_screen import tile


@pytest.fixture(scope="module")
def race_day_2025(engine):  # engine: skips these tests when there are no secrets
    return open_race_day(2025, 2025)


def unpack(values):
    """A trace's list of values; plotly packs numbers as {"dtype", "bdata"} (base64)."""
    if isinstance(values, dict):
        return np.frombuffer(base64.b64decode(values["bdata"]), dtype=values["dtype"]).tolist()
    return values


def traces(at, kind):
    """The plotly traces of one type ("scatter" or "bar") on the page, with x and y unpacked."""
    # shortcut: AppTest has no plotly accessor, so read the chart's JSON through at.get.
    found = []
    for chart in at.get("plotly_chart"):
        for t in json.loads(chart.proto.spec)["data"]:
            if t["type"] == kind:
                found.append(t | {"x": unpack(t["x"]), "y": unpack(t["y"])})
    return found


def dots(at):
    """3a's dots: {label: (median stop in seconds, championship position)}."""
    markers = [t for t in traces(at, "scatter") if t.get("mode") == "markers"]
    assert markers, "no scatter of median stop against championship position on the Race day screen"
    return {label: (x, y) for t in markers for label, x, y in zip(t["text"], t["x"], t["y"])}


def dot(at, team):
    """The (label, x, y) of a team's dot; the label starts with the team's name."""
    matches = [(label, *xy) for label, xy in dots(at).items() if label.startswith(team)]
    assert len(matches) == 1, f"expected one {team} dot, found {matches}"
    return matches[0]


def test_ac9_pit_crew_screen(race_day_2025):
    at = race_day_2025
    # 3a's headline names the champion and its median stop.
    assert any("McLaren" in h.value and "23.113 s" in h.value for h in at.subheader)
    # McLaren: 23.113 s, position 1, over 81 counted stops (the count rides in the dot's label).
    label, x, y = dot(at, "McLaren")
    assert (x, y) == (23.113, 1)
    assert "81" in label
    # Williams: 23.834 s, position 5.
    _, x, y = dot(at, "Williams")
    assert (x, y) == (23.834, 5)


def test_ac11_pit_crew_screen(race_day_2025):
    at = race_day_2025
    # The tile gives the faster group's gain, against the slower group's.
    assert tile(at, "Places gained, faster stoppers") == "0.67"
    delta = next(m.delta for m in at.metric if m.label == "Places gained, faster stoppers")
    assert delta == "+0.13 vs slower"
    # 3b's headline states both gains.
    assert any("Faster stoppers gained 0.67 places, slower 0.54" in h.value for h in at.subheader)
    # Two bars, one per group; each label carries its driver-race count.
    bars = traces(at, "bar")
    assert len(bars) == 1
    by_group = dict(zip(bars[0]["y"], bars[0]["x"]))
    assert len(by_group) == 2
    faster = next(g for g in by_group if "180" in g)
    slower = next(g for g in by_group if "224" in g)
    assert round(by_group[faster], 2) == 0.67
    assert round(by_group[slower], 2) == 0.54


def test_review_of_17_opening_sentence_and_headline_year(race_day_2025):
    at = race_day_2025
    assert "faster pit stops gained 0.67 places on average, against 0.54 for slower ones" in at.markdown[0].value
    assert any("won the 2025 title" in h.value for h in at.subheader)


def test_review_of_17_no_pit_data_shows_a_note_not_an_error(engine, monkeypatch):
    """design.md: a filter that leaves no rows shows a short note in place of an error."""
    import pandas as pd

    from dashboard import metrics

    monkeypatch.setattr(metrics, "team_pit_stops", lambda *a: pd.DataFrame(
        columns=["year", "constructor_id", "team", "stops", "median_stop", "position"]))
    monkeypatch.setattr(metrics, "places_gained_by_stop_speed", lambda *a: pd.DataFrame(
        columns=["year", "group", "driver_races", "places_gained"]))
    at = open_race_day(2025, 2025)  # open_race_day asserts the page raised no exception
    assert any("No data for these seasons" in i.value for i in at.info)
    assert [m.label for m in at.metric] == ["Mechanical retirement rate", "Top-10 starters' mechanical rate"]
