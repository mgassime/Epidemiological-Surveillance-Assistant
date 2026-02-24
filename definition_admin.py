import pandas as pd
import gradio as gr
import json
import re
from pathlib import Path
from model_client import generate

# ============================================================
# Configuration
# ============================================================
BASE_DIR = Path(__file__).parent
METADATA_FILE = BASE_DIR / "disease_metadata.xlsx"


# ============================================================
# Load Metadata (No strict column enforcement)
# ============================================================
def load_disease_metadata():
    return pd.read_excel(METADATA_FILE)


# ============================================================
# Build Simple Extraction Prompt
# ============================================================
def build_extraction_prompt(disease, case_definition):

    return f"""
Extract the required clinical criteria from this case definition
and provide synonyms for each criterion.

Disease: {disease}

Case definition:
{case_definition}

Return ONLY valid JSON in this exact format:

{{
  "logic": "AND",
  "criteria": [
    {{
      "name": "criterion",
      "synonyms": ["synonym1", "synonym2"]
    }}
  ]
}}

No explanations.
No markdown.
Start with {{ and end with }}.
""".strip()


# ============================================================
# Clean Model Output (remove code fences or extra text)
# ============================================================
def clean_json_response(text):

    text = text.strip()

    # Remove ```json fences
    text = re.sub(r"^```json", "", text, flags=re.IGNORECASE).strip()
    text = re.sub(r"^```", "", text).strip()
    text = re.sub(r"```$", "", text).strip()

    # Extract first JSON object if extra text exists
    start = text.find("{")
    end = text.rfind("}")

    if start != -1 and end != -1:
        text = text[start:end+1]

    return text.strip()


# ============================================================
# Generate + Save Structured Definition
# ============================================================
def generate_and_store_structured_definition(disease):

    if not disease:
        return "Select a disease first."

    df = load_disease_metadata()

    row_index = df[df["Disease"] == disease].index

    if len(row_index) == 0:
        return "Disease not found."

    idx = row_index[0]
    case_definition = df.loc[idx, "case_definition"]

    if not case_definition or pd.isna(case_definition):
        return "Case definition is empty."

    prompt = build_extraction_prompt(disease, case_definition)

    try:
        response = generate(prompt).strip()
    except Exception as e:
        return f"Model error: {e}"

    # Print raw response to terminal
    print("\n===== RAW MODEL RESPONSE =====")
    print(response)
    print("================================\n")

    # Clean common formatting issues
    cleaned = clean_json_response(response)

    try:
        parsed = json.loads(cleaned)
    except Exception as e:
        return f"Generated JSON invalid even after cleaning.\nError: {e}"

    # Save cleaned JSON back to Excel
    df.loc[idx, "structured_definition"] = json.dumps(parsed, indent=2)

    df.to_excel(METADATA_FILE, index=False)

    return "Structured definition generated and saved successfully."