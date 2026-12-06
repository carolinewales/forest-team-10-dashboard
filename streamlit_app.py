"""The dashboard's entry point: the F1 design, as built in sandbox/ (cover with video, Qualifying
package, Race-day package, Market). Run it with:  streamlit run streamlit_app.py

The team's first screens live on in team_app.py, where the screen tests still check them.
"""

import runpy
from pathlib import Path

runpy.run_path(str(Path(__file__).parent / "sandbox" / "app.py"))
