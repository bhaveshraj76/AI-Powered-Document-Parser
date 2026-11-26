import os
import json
import pandas as pd
import streamlit as st
from PIL import Image

from modules.ai_document_parser.settings_component import settings_component
from modules.ai_document_parser.parser_component.gemini_extractor import (
    process_document_with_gemini,
    extract_text_from_pdf,
    extract_text_from_docx,
)


def render():
    if "settings_df" not in st.session_state or st.session_state.settings_df is None:
        st.session_state.settings_df = settings_component.load_settings_df()

    settings_df = st.session_state.settings_df

    env_api_key = os.environ.get("GEMINI_API_KEY", "")
    
    with st.expander("API Key & Model Configuration", expanded=not bool(env_api_key)):
        col_key, col_model = st.columns([3, 1])
        with col_key:
            user_api_key = st.text_input(
                "Gemini API Key",
                value=st.session_state.get("gemini_api_key", env_api_key),
                type="password",
                placeholder="AIzaSy...",
                help="Enter your Gemini API key. If GEMINI_API_KEY environment variable is set, it will be used automatically."
            )
            st.session_state.gemini_api_key = user_api_key
        
        with col_model:
            selected_model = st.selectbox(
                "Model",
                options=["gemini-3.6-flash", "gemini-3.5-flash-lite", "gemini-3.1-pro-preview"],
                index=0
            )

    api_key_to_use = st.session_state.get("gemini_api_key") or env_api_key

    st.subheader("Active Headings / Target Schema")
    
    if settings_df is None or settings_df.empty:
        st.warning("No headings defined yet! Please go to **Extraction Settings** tab to define key words, data types, and descriptions.")
        st.info("Once key words are added in settings, they will automatically appear here as the target extraction fields.")
        return
    else:
        valid_df = settings_df[settings_df["Key Word"].str.strip() != ""]
        if valid_df.empty:
            st.warning("All rows in Extraction Settings are empty. Please enter key words in the **Extraction Settings** tab.")
            return

        with st.expander(f"View Target Fields ({len(valid_df)} fields configured)", expanded=False):
            st.dataframe(valid_df, use_container_width=True, hide_index=True)

    st.markdown("---")

    st.subheader("Document Upload")
    uploaded_files = st.file_uploader(
        "Choose document(s) to parse",
        type=["pdf", "png", "jpg", "jpeg", "webp", "docx", "txt", "csv"],
        accept_multiple_files=True,
        help="Upload PDF, Image, DOCX, TXT, or CSV files for structured AI extraction."
    )

    if not uploaded_files:
        st.info("Please upload one or more documents above to proceed.")
        return

    for index, file in enumerate(uploaded_files):
        st.markdown(f"### Document {index + 1}: `{file.name}`")
        
        file_bytes = file.read()
        file.seek(0) # Reset stream pointer
        
        file_size_kb = len(file_bytes) / 1024
        mime_type = file.type or "application/octet-stream"
        ext = os.path.splitext(file.name)[1].lower()

        # Display File Metadata & Preview
        col_preview, col_info = st.columns([1, 1])

        with col_preview:
            st.write(f"**Size**: `{file_size_kb:.1f} KB` | **Type**: `{mime_type}`")
            if ext in [".png", ".jpg", ".jpeg", ".webp"] or mime_type.startswith("image/"):
                try:
                    img = Image.open(file)
                    st.image(img, caption=file.name, use_container_width=True)
                except Exception as img_err:
                    st.warning(f"Could not render image preview: {img_err}")
            elif ext == ".pdf":
                st.write("**PDF Document**")
                pdf_text = extract_text_from_pdf(file_bytes)
                if pdf_text:
                    with st.expander("Preview Extracted Text from PDF", expanded=False):
                        st.text_area("PDF Text", pdf_text[:1500] + ("..." if len(pdf_text) > 1500 else ""), height=150)
            elif ext == ".docx":
                st.write("**Word Document**")
                docx_text = extract_text_from_docx(file_bytes)
                if docx_text:
                    with st.expander("Preview Extracted Text from DOCX", expanded=False):
                        st.text_area("DOCX Text", docx_text[:1500] + ("..." if len(docx_text) > 1500 else ""), height=150)
            elif ext in [".txt", ".csv", ".json", ".md"]:
                st.write("**Text Document**")
                text_preview = file_bytes.decode("utf-8", errors="replace")
                with st.expander("Preview Document Content", expanded=False):
                    st.text_area("Content", text_preview[:1500] + ("..." if len(text_preview) > 1500 else ""), height=150)

        with col_info:
            extract_button = st.button(
                f"⚡ Extract JSON from `{file.name}`",
                key=f"btn_extract_{index}_{file.name}",
                type="primary",
                use_container_width=True
            )

        # Trigger Extraction when clicked or stored in session
        session_result_key = f"result_{file.name}_{file_size_kb}"

        if extract_button:
            if not api_key_to_use:
                st.error("API Key missing! Please enter your Gemini API Key in the configuration section above.")
            else:
                with st.spinner(f"Extracting JSON data from `{file.name}` using {selected_model}..."):
                    result_json, error_msg = process_document_with_gemini(
                        file_bytes=file_bytes,
                        filename=file.name,
                        mime_type=mime_type,
                        settings_df=valid_df,
                        api_key=api_key_to_use,
                        model_name=selected_model
                    )

                    if error_msg:
                        st.error(f"Extraction Failed: {error_msg}")
                    else:
                        st.session_state[session_result_key] = result_json
                        st.toast(f"Successfully extracted data from {file.name}!", icon="✅")

        # Display Extraction Output if available
        if session_result_key in st.session_state:
            result_data = st.session_state[session_result_key]
            
            st.success("Extraction Complete!")
            
            tab_json, tab_table, tab_raw = st.tabs(["Formatted JSON", "Data Table", "Raw Output"])

            with tab_json:
                st.json(result_data)

            with tab_table:
                # Convert dictionary to key-value table
                try:
                    table_rows = []
                    for k, v in result_data.items():
                        table_rows.append({
                            "Key Word / Heading": k,
                            "Extracted Value": json.dumps(v) if isinstance(v, (dict, list)) else str(v)
                        })
                    res_df = pd.DataFrame(table_rows)
                    st.dataframe(res_df, use_container_width=True, hide_index=True)
                except Exception as table_err:
                    st.write(result_data)

            with tab_raw:
                json_str = json.dumps(result_data, indent=2, ensure_ascii=False)
                st.code(json_str, language="json")

            # Download Options
            json_export_bytes = json.dumps(result_data, indent=2, ensure_ascii=False).encode("utf-8")
            
            # Prepare CSV byte stream
            try:
                flattened = {k: (json.dumps(v) if isinstance(v, (dict, list)) else v) for k, v in result_data.items()}
                csv_df = pd.DataFrame([flattened])
                csv_bytes = csv_df.to_csv(index=False).encode("utf-8")
            except Exception:
                csv_bytes = b""

            col_dl1, col_dl2 = st.columns(2)
            with col_dl1:
                st.download_button(
                    label="Download JSON",
                    data=json_export_bytes,
                    file_name=f"{os.path.splitext(file.name)[0]}_parsed.json",
                    mime="application/json",
                    use_container_width=True,
                    key=f"dl_json_{index}"
                )
            with col_dl2:
                if csv_bytes:
                    st.download_button(
                        label="Download CSV",
                        data=csv_bytes,
                        file_name=f"{os.path.splitext(file.name)[0]}_parsed.csv",
                        mime="text/csv",
                        use_container_width=True,
                        key=f"dl_csv_{index}"
                    )

        st.markdown("---")