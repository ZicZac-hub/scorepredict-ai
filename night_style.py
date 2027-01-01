"""The match centre's look for the two testing pages that Streamlit draws itself.

Colours, type and spacing only. It reads nothing but night_style.css, and the pages' own files, words and values stay as they are.
The fonts are the ones already kept for the match centre; without them the system font is used.
"""
from pathlib import Path

CSS = "<style>\n" + (Path(__file__).parent / "night_style.css").read_text(encoding="utf-8") + "</style>"


def apply(st):
    st.markdown(CSS, unsafe_allow_html=True)
