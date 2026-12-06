"""The house style holds: the chart helpers draw what design.md promises.

These run without the database. They guard the rules every view relies on,
so a change to dashboard/charts.py that breaks one shows up here first.
"""

import pandas as pd
from streamlit.testing.v1 import AppTest

from dashboard import charts

REGIONS = pd.DataFrame(
    {"region": ["North", "South", "East", "West"], "sales": [80.0, 830.0, 380.0, 260.0]}
)


def test_numbers_are_written_the_house_way():
    assert charts.fmt(1234.4, "money") == "$1,234"
    assert charts.fmt(5.65, "money") == "$5.65"  # small amounts keep their cents
    assert charts.fmt(1234, "count") == "1,234"
    assert charts.fmt(0.1234, "percent") == "12.3%"
    assert charts.fmt(0.666, "number") == "0.67"
    assert charts.fmt(23.1134, "seconds") == "23.113 s"


def test_scatter_highlights_one_item_and_can_put_rank_1_on_top():
    teams = pd.DataFrame({"team": ["McLaren", "Williams"], "stop": [23.1, 23.8], "pos": [1, 5]})
    fig = charts.scatter(teams, "stop", "pos", "team", highlight="McLaren", reverse_y=True)
    assert list(fig.data[0].marker.color) == [charts.ACCENT, charts.NEUTRAL]
    assert fig.layout.yaxis.autorange == "reversed"


def test_heat_grid_puts_the_first_row_on_top():
    cells = pd.DataFrame({"start": [1, 1, 2, 2], "finish": [1, 2, 1, 2], "p": [0.7, 0.3, 0.2, 0.8]})
    fig = charts.heat_grid(cells, "start", "finish", "p")
    assert fig.data[0].z.tolist() == [[0.7, 0.3], [0.2, 0.8]]
    assert fig.layout.yaxis.autorange == "reversed"


def test_ranked_bar_puts_the_largest_on_top_in_the_accent():
    fig = charts.ranked_bar(REGIONS, "region", "sales")
    bar = fig.data[0]
    assert fig.layout.yaxis.categoryorder == "total ascending"  # largest drawn on top
    assert list(bar.y) == ["South", "East", "West", "North"]
    assert list(bar.marker.color) == [charts.ACCENT] + [charts.NEUTRAL] * 3


def test_ranked_bar_can_highlight_another_item():
    fig = charts.ranked_bar(REGIONS, "region", "sales", highlight="North")
    colors = dict(zip(fig.data[0].y, fig.data[0].marker.color))
    assert colors["North"] == charts.ACCENT
    assert colors["South"] == charts.NEUTRAL


def test_ranked_bar_keeps_only_the_top_items():
    fig = charts.ranked_bar(REGIONS, "region", "sales", top=2)
    assert list(fig.data[0].y) == ["South", "East"]


def test_trend_line_labels_the_latest_value():
    months = pd.DataFrame(
        {"month": pd.to_datetime(["2026-02-01", "2026-01-01"]), "orders": [120, 100]}
    )
    fig = charts.trend_line(months, "month", "orders", kind="count")
    assert fig.layout.annotations[0].text == "120"


def test_trend_line_single_season_shows_a_dot():
    """Issue #45: one season has no line to draw, so it shows as a dot; several seasons stay a line."""
    one = charts.trend_line(pd.DataFrame({"year": [2025], "rate": [0.667]}), "year", "rate", kind="percent")
    assert "markers" in one.data[0].mode
    assert one.layout.annotations[0].text == "66.7%"  # the value is still labelled
    many = charts.trend_line(pd.DataFrame({"year": [2024, 2025], "rate": [0.5, 0.667]}), "year", "rate", kind="percent")
    assert many.data[0].mode == "lines"


def test_trend_line_season_axis_whole_years():
    """Issue #45: the season axis never shows labels such as 2,024.5."""
    one = charts.trend_line(pd.DataFrame({"year": [2025], "rate": [0.667]}), "year", "rate", kind="percent")
    assert one.layout.xaxis.tickformat == "d"
    assert one.layout.xaxis.dtick == 1  # only whole-year ticks around a single season
    many = charts.trend_line(pd.DataFrame({"year": list(range(2000, 2026)), "rate": [0.5] * 26}), "year", "rate",
                             kind="percent")
    assert many.layout.xaxis.tickformat == "d"


def test_kpi_row_shows_each_tile_with_its_comparison():
    def page():
        from dashboard import charts

        charts.kpi_row(
            [
                {"label": "Revenue", "value": 2328.6, "kind": "money", "delta": 12.9, "versus": "vs last year"},
                {"label": "Customers", "value": 59, "kind": "count"},
            ]
        )

    app = AppTest.from_function(page).run()
    assert [m.value for m in app.metric] == ["$2,329", "59"]
    assert app.metric[0].delta == "+$13 vs last year"
