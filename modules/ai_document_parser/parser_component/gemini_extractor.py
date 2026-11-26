import os
import json
import io
import pandas as pd
from typing import Dict, Any, Tuple
import pypdf
import docx
from google import genai
from google.genai import types


def extract_text_from_pdf(file_bytes: bytes) -> str:
    try:
        reader = pypdf.PdfReader(io.BytesIO(file_bytes))
        text_parts = []
        for i, page in enumerate(reader.pages):
            page_text = page.extract_text()
            if page_text:
                text_parts.append(f"--- Page {i+1} ---\n{page_text}")
        return "\n\n".join(text_parts)
    except Exception as e:
        return f"[PDF text extraction warning: {str(e)}]"


def extract_text_from_docx(file_bytes: bytes) -> str:
    try:
        doc = docx.Document(io.BytesIO(file_bytes))
        full_text = []
        for para in doc.paragraphs:
            if para.text.strip():
                full_text.append(para.text)
        for table in doc.tables:
            for row in table.rows:
                row_text = [cell.text.strip() for cell in row.cells if cell.text.strip()]
                if row_text:
                    full_text.append(" | ".join(row_text))
        return "\n".join(full_text)
    except Exception as e:
        return f"[DOCX extraction error: {str(e)}]"


def build_extraction_prompt(settings_df: pd.DataFrame) -> str:
    schema_descriptions = []
    for idx, row in settings_df.iterrows():
        kw = str(row.get("Key Word", "")).strip()
        dt = str(row.get("Type", "String")).strip()
        desc = str(row.get("Description", "")).strip()
        if kw:
            schema_descriptions.append(f'- "{kw}" (Type: {dt}): {desc}')

    fields_str = "\n".join(schema_descriptions)

    prompt = f"""You are an expert document parser. Extract the required fields from the document accurately.

Requested Fields to Extract:
{fields_str}

Extraction Rules:
1. Return ONLY a valid JSON object where keys match the exact "Key Word" names listed above.
2. For each key, extract the exact corresponding value from the document according to its specified type:
   - String: Text value
   - Numeric: Number (integer or float)
   - Date: ISO formatted date string (YYYY-MM-DD) or exact extracted date string
   - Boolean: true or false
   - List: Array of extracted items
   - Object: Nested JSON object
3. If a field is not found or not mentioned in the document, set its value to null (or empty string/list if appropriate).
4. Do not include any commentary, explanations, or markdown code block markers outside the JSON. Return pure JSON.
"""
    return prompt


def process_document_with_gemini(
    file_bytes: bytes,
    filename: str,
    mime_type: str,
    settings_df: pd.DataFrame,
    api_key: str,
    model_name: str = "gemini-3.6-flash"
) -> Tuple[Dict[str, Any], str]:
    """
    Process document with Gemini API and extract JSON matching settings_df schema.
    Returns (result_dict, error_message).
    """
    if not api_key:
        return {},

    if settings_df is None or settings_df.empty:
        return {}, "No extraction settings found. Please define key words in Extraction Settings first."

    valid_settings = settings_df[settings_df["Key Word"].str.strip() != ""]
    if valid_settings.empty:
        return {}, "No valid Key Words found in Extraction Settings. Please add key words first."

    try:
        client = genai.Client(api_key=api_key)
        prompt = build_extraction_prompt(valid_settings)

        contents = []

        ext = os.path.splitext(filename)[1].lower()

        if mime_type.startswith("image/"):
            image_part = types.Part.from_bytes(data=file_bytes, mime_type=mime_type)
            contents.append(image_part)
            contents.append(prompt)

        elif mime_type == "application/pdf" or ext == ".pdf":
            pdf_part = types.Part.from_bytes(data=file_bytes, mime_type="application/pdf")
            contents.append(pdf_part)
            contents.append(prompt)

        elif ext == ".docx":
            text_content = extract_text_from_docx(file_bytes)
            contents.append(f"Document Text:\n\n{text_content}\n\n{prompt}")

        elif ext in [".txt", ".csv", ".log", ".md", ".json"]:
            text_content = file_bytes.decode("utf-8", errors="replace")
            contents.append(f"Document Text:\n\n{text_content}\n\n{prompt}")

        else:
            fallback_part = types.Part.from_bytes(data=file_bytes, mime_type=mime_type or "application/octet-stream")
            contents.append(fallback_part)
            contents.append(prompt)

        system_instruction = "You are a precise data extraction system. You parse documents and output strictly valid JSON matching the requested schema."

        response = client.models.generate_content(
            model=model_name,
            contents=contents,
            config=types.GenerateContentConfig(
                system_instruction=system_instruction,
                response_mime_type="application/json",
                temperature=0.1,
            )
        )

        response_text = response.text or ""
        cleaned_text = response_text.strip()
        if cleaned_text.startswith("```"):
            lines = cleaned_text.splitlines()
            if lines[0].startswith("```"):
                lines = lines[1:]
            if lines and lines[-1].startswith("```"):
                lines = lines[:-1]
            cleaned_text = "\n".join(lines).strip()

        result_json = json.loads(cleaned_text)
        return result_json, ""

    except json.JSONDecodeError as je:
        return {}, f"Failed to parse JSON output from AI response. Raw output:\n{response_text}"
    except Exception as e:
        return {}, f"Error during Gemini processing: {str(e)}"
