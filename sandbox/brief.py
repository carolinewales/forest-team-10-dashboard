"""Anne's brief: the stakeholder email that started the dashboard, word for word.

Part of the sandbox app: run  sandbox/app.py  (see its docstring).
"""

import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).parent)]

import streamlit as st  # noqa: E402

import f1_style as f1  # noqa: E402

# Read from the file so the page never drifts from Anne's words.
BRIEF = (Path(__file__).resolve().parents[1] / "briefs" / "stakeholder-email.md").read_text(encoding="utf-8")

f1.setup()
f1.header("Gridline Motorsport · 2027 product review", "Anne's ", "brief",
          "The email that started this dashboard, word for word. Data from the <b>gridline</b> database.")
st.markdown(BRIEF)
