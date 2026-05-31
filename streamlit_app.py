"""Fencing Time XML Generator — individual and team event converters."""

import importlib

import streamlit as st

import fencing_time_convert
import fencing_time_team_convert
import fencing_time_utils
import streamlit_shared

for module in (
    fencing_time_utils,
    fencing_time_convert,
    fencing_time_team_convert,
    streamlit_shared,
):
    importlib.reload(module)

st.set_page_config(page_title="Fencing Time XML Generator", layout="wide")

page = st.navigation(
    [
        st.Page("app_pages/individual_events.py", title="Individual events", icon=":material/person:"),
        st.Page("app_pages/team_events.py", title="Team events", icon=":material/groups:"),
    ],
    position="top",
)

st.title("Fencing Time XML Generator")
page.run()
