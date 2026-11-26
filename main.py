import streamlit as st
from enum import Enum
from modules.ai_document_parser import ai_parser_ui
from modules.ai_document_parser.settings_component.settings_component import load_settings_df
import pandas as pd


if "settings_df" not in st.session_state:
    st.session_state.settings_df = load_settings_df()

st.set_page_config(layout="wide")
st.title("AI Powered Document Parser")


#------------------#
ai_parser_ui.render()