import pandas as pd
import gradio as gr
from pathlib import Path

# ============================================================
# Configuration
# ============================================================
BASE_DIR = Path(__file__).parent

METADATA_FILE = BASE_DIR / "disease_metadata.xlsx"
CURRENT_WEEK_FILE = BASE_DIR / "current_week.xlsx"
HISTORICAL_FILE = BASE_DIR / "historical_timeseries.xlsx"

PREVIEW_ROWS = 5

# ============================================================
# Data loaders
# ============================================================
def load_excel_preview(file_path, sheet_name=None):
    if not file_path.exists():
        return pd.DataFrame({"Error": [f"{file_path.name} not found"]})

    if sheet_name is None:
        df = pd.read_excel(file_path)
    else:
        df = pd.read_excel(file_path, sheet_name=sheet_name)

    return df.head(PREVIEW_ROWS)


def get_historical_years():
    if not HISTORICAL_FILE.exists():
        return []
    xls = pd.ExcelFile(HISTORICAL_FILE)
    return xls.sheet_names


def load_historical_preview(year):
    if not year:
        return pd.DataFrame()
    return load_excel_preview(HISTORICAL_FILE, sheet_name=year)

# ============================================================
# TAB UI builder (THIS IS WHAT UI.py IMPORTS)
# ============================================================
def build_data_tab():
    """
    Builds the Data tab UI.
    Must be called INSIDE the mother UI Tabs.
    """

    gr.Markdown("### Data")
    gr.Markdown(
        "Read-only preview of datasets used by the surveillance system. "
        "These data sources are shared across analytical modules."
    )

    # ====================================================
    # Disease Metadata
    # ====================================================
    with gr.Accordion("Disease Metadata", open=True):
        gr.Dataframe(
            value=load_excel_preview(METADATA_FILE),
            label="Disease Metadata (Preview)",
            interactive=False
        )

    # ====================================================
    # Current Week Data
    # ====================================================
    with gr.Accordion("Current Week Data", open=True):
        gr.Dataframe(
            value=load_excel_preview(CURRENT_WEEK_FILE),
            label="Current Week Data (Preview)",
            interactive=False
        )

    # ====================================================
    # Historical Data
    # ====================================================
    with gr.Accordion("Historical Data", open=True):

        historical_years = get_historical_years()

        year_selector = gr.Dropdown(
            choices=historical_years,
            label="Select Year",
            value=historical_years[0] if historical_years else None
        )

        historical_preview = gr.Dataframe(
            label="Historical Data (Preview)",
            interactive=False
        )

        year_selector.change(
            fn=load_historical_preview,
            inputs=year_selector,
            outputs=historical_preview
        )

        # Load default preview
        if historical_years:
            historical_preview.value = load_historical_preview(historical_years[0])

    gr.Markdown(
        "---\n"
        "**Note:** This tab provides data visibility only. "
        "No analysis or interpretation is performed here."
    )
