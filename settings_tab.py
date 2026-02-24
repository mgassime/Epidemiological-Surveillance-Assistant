import gradio as gr
import pandas as pd
from pathlib import Path
from definition_admin import generate_and_store_structured_definition

# ============================================================
# Configuration
# ============================================================
BASE_DIR = Path(__file__).parent
METADATA_FILE = BASE_DIR / "disease_metadata.xlsx"

# ============================================================
# Helper: Load Disease List
# ============================================================
def load_disease_list():
    df = pd.read_excel(METADATA_FILE)
    return sorted(df["Disease"].unique())

# ============================================================
# SETTINGS TAB BUILDER
# ============================================================
def build_settings_tab():

    gr.Markdown("## System Settings")

    gr.Markdown("### Case Definition Configuration")

    disease_list = load_disease_list()

    disease_selector = gr.Dropdown(
        choices=disease_list,
        label="Select Disease"
    )

    generate_button = gr.Button(
        "Generate Structured Definition (AI)"
    )

    status_output = gr.Textbox(
        label="Status",
        lines=3,
        interactive=False
    )

    generate_button.click(
        fn=generate_and_store_structured_definition,
        inputs=disease_selector,
        outputs=status_output
    )

    gr.Markdown("""
    This will:
    - Read the case_definition column
    - Generate structured JSON using AI
    - Save it into structured_definition column
    
    Use only when definition changes.
    """)