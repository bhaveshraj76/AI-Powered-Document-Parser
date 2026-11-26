import streamlit as st
from enum import Enum

from modules.ai_document_parser.parser_component import parser_component
from modules.ai_document_parser.settings_component import settings_component

class ParserOptions(Enum):
    SETTINGS = 0
    PARSER = 1

class ParserNav:

    def __init__(self):
        self.state = ParserOptions.SETTINGS

    def toggle(self, option):
        self.state = option

    def get_state(self):
        return self.state

    def __str__(self):
        return f"{self.state} is choosen"

def render():
    if "parser_nav_state" not in st.session_state:
        st.session_state.parser_nav_state = ParserOptions.SETTINGS

    left, right = st.columns(2)

    if left.button("Extraction Settings", use_container_width=True):
        st.session_state.parser_nav_state = ParserOptions.SETTINGS
        st.rerun()

    if right.button("Parser", use_container_width=True):
        st.session_state.parser_nav_state = ParserOptions.PARSER
        st.rerun()

    if st.session_state.parser_nav_state == ParserOptions.SETTINGS:
        settings_component.render()

    elif st.session_state.parser_nav_state == ParserOptions.PARSER:
        parser_component.render()