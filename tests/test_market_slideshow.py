"""Market background slideshow: every slide's photo ships in static/, is credited, and static serving is on."""

import tomllib
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]


def test_every_slide_photo_is_in_the_repo_and_static_serving_is_on():
    import sys
    sys.path.insert(0, str(ROOT / "sandbox"))
    import f1_style
    assert len(f1_style.SLIDES) == 6
    shown = [f for _, files in f1_style.SHOW for f in files]
    assert sorted(shown) == sorted(f for f, *_ in f1_style.SLIDES)  # every credited photo is shown, and only those
    for file, *_ in f1_style.SLIDES:
        assert (ROOT / "static" / "market" / file).is_file(), file
    config = tomllib.loads((ROOT / ".streamlit" / "config.toml").read_text(encoding="utf-8"))
    assert config["server"]["enableStaticServing"] is True


@pytest.mark.usefixtures("fresh_app_state")
def test_market_page_runs_the_slides_and_credits_each_photo(engine):
    app = AppTest.from_file(str(ROOT / "streamlit_app.py"), default_timeout=90).run()
    app.switch_page(str(ROOT / "sandbox" / "market.py")).run()
    assert not app.exception
    html = " ".join(m.value for m in app.markdown)
    import f1_style
    for file, name, credit, _ in f1_style.SLIDES:
        assert f'src="app/static/market/{file}"' in html
        assert name in html and credit in html
    assert 'class="banner"' not in html  # the slideshow replaced the banner photo
