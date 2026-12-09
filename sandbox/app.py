"""Gridline sandbox app: The call, Qualifying package, Race-day package and Market in the race-broadcast look.

Run from the repo root (the theme flags keep the team's config.toml untouched):
  streamlit run sandbox/app.py --theme.base dark \
      --theme.primaryColor "#E10600" --theme.backgroundColor "#0E0F13" \
      --theme.secondaryBackgroundColor "#16181E" --theme.textColor "#F2F3F5"
Sandbox only (q1-sandbox branch).
"""

import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).parent)]

# A deploy updates the files but keeps the running server, which would go on using the copies of
# dashboard/ and sandbox/ modules it imported before (an AttributeError for any new function).
# Forget them, so every run imports the code as it is on disk. Our own modules only: cheap.
for name, module in list(sys.modules.items()):
    file = getattr(module, "__file__", None) or ""
    imported = not name.startswith(("<", "__main__"))  # never the script that is running right now
    if imported and (name == "dashboard" or name.startswith("dashboard.") or Path(file).parent == Path(__file__).parent):
        del sys.modules[name]

import streamlit as st  # noqa: E402

st.set_page_config(page_title="Gridline · Product review", layout="wide")
here = Path(__file__).parent
st.navigation([
    st.Page(here / "brief.py", title="Anne's brief", icon=":material/mail:", default=True),  # the app opens on the brief
    st.Page(here / "cover.py", title="The call", icon=":material/sports_score:"),
    st.Page(here / "q1_saturday.py", title="Qualifying package", icon=":material/timer:", url_path="qualifying"),
    st.Page(here / "race_day.py", title="Race-day package", icon=":material/build:", url_path="race-day"),
    st.Page(here / "market.py", title="Market", icon=":material/emoji_events:", url_path="market"),
]).run()
