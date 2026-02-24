import pandas as pd
import gradio as gr
from pathlib import Path
from model_client import generate

# ============================================================
# Configuration
# ============================================================
BASE_DIR = Path(__file__).parent
METADATA_FILE = BASE_DIR / "disease_metadata.xlsx"

MAX_CASES = 10

# 🔒 SINGLE SOURCE OF TRUTH — MUST MATCH EXCEL EXACTLY
REQUIRED_COLUMNS = {
    "disease_id",
    "Disease",
    "case_definition",
    "alert_threshold",
    "outbreak_threshold",
}

# ============================================================
# Data loading & validation
# ============================================================
def load_disease_metadata():
    df = pd.read_excel(METADATA_FILE)

    missing = REQUIRED_COLUMNS - set(df.columns)
    if missing:
        raise ValueError(
            f"Excel schema error. Missing columns: {missing}\n"
            f"Expected columns: {REQUIRED_COLUMNS}"
        )

    return df


def get_disease_metadata(disease):
    df = load_disease_metadata()
    row = df[df["Disease"] == disease]

    if row.empty:
        return "", "", ""

    return (
        str(row.iloc[0]["case_definition"]),
        str(row.iloc[0]["alert_threshold"]),
        str(row.iloc[0]["outbreak_threshold"]),
    )

# ============================================================
# Case input normalization
# ============================================================
def normalize_cases_from_text(text):
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    truncated = lines[:MAX_CASES]
    warning = ""
    if len(lines) > MAX_CASES:
        warning = (
            f"Input contains more than {MAX_CASES} cases. "
            f"Only the first {MAX_CASES} were used."
        )
    return truncated, warning


def normalize_cases_from_csv(file, has_header):
    df = pd.read_csv(file)

    if has_header:
        df = df.iloc[1:]

    cases = []
    for _, row in df.iterrows():
        cells = [
            str(c).strip()
            for c in row.tolist()
            if str(c).strip() and str(c).lower() != "nan"
        ]
        if cells:
            cases.append(", ".join(cells))

    truncated = cases[:MAX_CASES]
    warning = ""
    if len(cases) > MAX_CASES:
        warning = (
            f"CSV contains more than {MAX_CASES} cases. "
            f"Only the first {MAX_CASES} were used."
        )

    return truncated, warning

# ============================================================
# Prompt builder
# ============================================================
def build_batch_prompt(disease, case_definition, cases):
    cases_text = "\n".join(
        [f"{i+1}. {case}" for i, case in enumerate(cases)]
    )

    return f"""
You are assisting with disease surveillance.

Selected disease:
{disease}

Standard case definition:
{case_definition}

Below are case summaries.

Task:
Identify which case numbers (if any) are suspected {disease}
based on the case definition.

Rules:
- Only list case numbers.
- If none match, say "None".
- Do not discuss other diseases.
- Do not add explanations.

Cases:
{cases_text}
""".strip()

# ============================================================
# Model-backed logic
# ============================================================
def run_case_check(
    disease,
    case_definition,
    case_text,
    csv_file,
    csv_has_header
):
    if not disease:
        return "Please select a disease."

    if csv_file is not None:
        cases, warning = normalize_cases_from_csv(csv_file, csv_has_header)
    else:
        cases, warning = normalize_cases_from_text(case_text)

    if not cases:
        return "No valid cases found."

    prompt = build_batch_prompt(disease, case_definition, cases)

    try:
        model_response = generate(prompt)
    except Exception as e:
        return f"Model error: {e}"

    result = ""
    if warning:
        result += f"WARNING: {warning}\n\n"

    result += "Model screening result:\n"
    result += model_response.strip()

    return result

# ============================================================
# TAB UI builder (CHILD MODULE)
# ============================================================
def build_case_definition_screening_tab():
    df = load_disease_metadata()
    disease_list = sorted(df["Disease"].unique())

    gr.Markdown("### Case Definition Screening")

    disease_selector = gr.Dropdown(
        choices=disease_list,
        label="Select Disease",
        interactive=True
    )

    case_definition = gr.Textbox(
        label="Case Definition",
        lines=4,
        interactive=False
    )

    alert_threshold = gr.Textbox(
        label="Alert Threshold",
        interactive=False
    )

    outbreak_threshold = gr.Textbox(
        label="Outbreak Threshold",
        interactive=False
    )

    disease_selector.change(
        fn=get_disease_metadata,
        inputs=disease_selector,
        outputs=[
            case_definition,
            alert_threshold,
            outbreak_threshold
        ]
    )

    gr.Markdown("### Case Input")

    case_text = gr.Textbox(
        label="Enter Cases (one case per line)",
        lines=8
    )

    csv_file = gr.File(
        label="Import CSV (optional)",
        file_types=[".csv"]
    )

    csv_has_header = gr.Checkbox(
        label="First row contains headers",
        value=True
    )

    check_button = gr.Button("Check Now")

    check_result = gr.Textbox(
        label="Screening Result",
        lines=8,
        interactive=False
    )

    check_button.click(
        fn=run_case_check,
        inputs=[
            disease_selector,
            case_definition,
            case_text,
            csv_file,
            csv_has_header
        ],
        outputs=check_result
    )

    gr.Markdown(
        f"**Safety rule:** Only the first {MAX_CASES} cases are processed per run.\n\n"
        "**Decision Support Tool:** Final case classification must be verified "
        "by the surveillance focal point."
    )
