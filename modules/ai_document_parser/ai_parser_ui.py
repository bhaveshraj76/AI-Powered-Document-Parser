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
    parser_nav = ParserNav()

    left, right = st.columns(2)

    if left.button("Extraction Settings", width="stretch"):
        parser_nav.toggle(ParserOptions.SETTINGS)

    if right.button("Parser", width="stretch"):
        parser_nav.toggle(ParserOptions.PARSER)

    if(parser_nav.get_state() == ParserOptions.SETTINGS):
        settings_component.render()
        
    if(parser_nav.get_state() == ParserOptions.PARSER):
        parser_component.render()