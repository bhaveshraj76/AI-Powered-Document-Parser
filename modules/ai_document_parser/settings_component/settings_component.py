import os
import streamlit as st
import pandas as pd
import constants.constants as con

actions = con.actions
data_types = con.data_types
SETTINGS_FILE = os.path.join(os.getcwd(), "settings_data.csv")


def load_settings_df():
    default_df = pd.DataFrame(
        {
            "Key Word": [],
            "Type": [],
            "Description": []
        }
    )

    if not os.path.exists(SETTINGS_FILE):
        return default_df

    try:
        df = pd.read_csv(SETTINGS_FILE)
        if df.empty:
            return default_df
        for col in ["Key Word", "Type", "Description"]:
            if col not in df.columns:
                df[col] = ""
        return df[["Key Word", "Type", "Description"]]
    except Exception:
        return default_df


def save_settings_df(df):
    if df is None or df.empty:
        empty_df = pd.DataFrame(
            {
                "Key Word": [],
                "Type": [],
                "Description": []
            }
        )
        empty_df.to_csv(SETTINGS_FILE, index=False)
        return

    df = df.copy()
    for col in ["Key Word", "Type", "Description"]:
        if col not in df.columns:
            df[col] = ""
    df = df[["Key Word", "Type", "Description"]]
    df.to_csv(SETTINGS_FILE, index=False)


def render():
    if "settings_df" not in st.session_state or st.session_state.settings_df is None:
        st.session_state.settings_df = load_settings_df()

    col1, col2, col3 = st.columns(3)

    key_word = col1.text_input("Key Word", placeholder="Key Word")
    data_type = col2.selectbox("Type", data_types)
    desc = col3.text_input("Description", placeholder="description")

    if st.button("ADD", use_container_width=True):
        if key_word and data_type and desc:
            new_row = pd.DataFrame([{
                "Key Word": key_word,
                "Type": data_type,
                "Description": desc
            }])

            st.session_state.settings_df = pd.concat(
                [st.session_state.settings_df, new_row],
                ignore_index=True
            )
            save_settings_df(st.session_state.settings_df)
            st.rerun()
        else:
            st.toast("Seems like some columns are not filled!!", icon="⚠️")

    st.write("### Current Settings")
    st.caption(
        "Tip: Edit cells directly. Use the + button to add a row and the row checkbox to delete selected rows."
    )

    st.session_state.settings_df = st.data_editor(
        st.session_state.settings_df,
        num_rows="dynamic",
        use_container_width=True,
        hide_index=True,
        key="settings_editor",
        disabled=False,
    )
    save_settings_df(st.session_state.settings_df)