import streamlit as st
from enum import Enum
from modules.ai_chatbot import ai_chatbot_ui
from modules.ai_document_parser import ai_parser_ui
from modules.ai_document_parser.settings_component.settings_component import load_settings_df
import pandas as pd


if "settings_df" not in st.session_state:
    st.session_state.settings_df = load_settings_df()

st.set_page_config(layout="wide")
st.title("AI Powered Document Parser")


class AiOptions(Enum):
    PARSER = 0
    BOT = 1


# There are two options
class AiNavigator:

    def __init__(self):
        self.state = AiOptions.PARSER

    def toggle(self, option):
        self.state = option

    def get_state(self):
        return self.state

    def __str__(self):
        return f"{self.state} is chosen currently"

def Ai_Parser():
    ai_parser_ui.render()

def Ai_Document_Chatbot():
    ai_chatbot_ui.render()


ai_nav = AiNavigator()

pages ={
    "Menu":[Ai_Parser, Ai_Document_Chatbot]
}

pg = st.navigation(pages)
pg.run()