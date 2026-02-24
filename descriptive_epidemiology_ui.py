# descriptive_epidemiology_ui.py

import gradio as gr
import pandas as pd
from model_client import generate

# ✅ ADDED imports for save logic
from save_service import save_step
import uuid


# ✅ ADDED investigation/session ID
INVESTIGATION_ID = str(uuid.uuid4())


DESCRIPTIVE_EPI_PROMPT = """
You are a public health surveillance and outbreak investigation assistant.

A line list from a suspected outbreak investigation is provided below.

Line list summary (first rows shown):
{data_preview}

Column names:
{columns}

Task:
Provide a descriptive epidemiology analysis based on the available data.

Your analysis MUST include the following sections:

1) Time (When)
   - Describe onset pattern
   - Identify peaks or clustering
   - Suggest outbreak type (e.g., point source, continuous, propagated) if possible

2) Place (Where)
   - Describe geographic distribution
   - Note clustering or spread

3) Person (Who)
   - Describe age and sex distribution
   - Comment on severity (hospitalization, deaths if present)

4) Key patterns and exposures
   - Summarize common symptoms and exposures
   - Highlight notable differences between groups if visible

5) Interpretation
   - What does the descriptive epidemiology suggest?
   - Which hypotheses are supported or weakened?

6) Key data gaps
   - Important missing or incomplete information

7) Suggested next steps
   - Further descriptive analysis
   - Analytic epidemiology
   - Field investigation actions

Rules:
- Do NOT assign a definitive diagnosis.
- Do NOT invent data not present in the line list.
- Clearly state uncertainty when information is insufficient.
- Focus on public health investigation, not treatment.
- Keep the analysis practical and field-oriented.
"""


def run_descriptive_epidemiology(csv_file):
    if csv_file is None:
        return "⚠️ Please upload a CSV line list."

    try:
        df = pd.read_csv(csv_file.name)
    except Exception as e:
        return f"❌ Failed to read CSV file: {e}"

    if df.empty:
        return "⚠️ The uploaded CSV file is empty."

    # Basic preview for the model (avoid dumping full dataset)
    data_preview = df.head(5).to_string(index=False)
    columns = ", ".join(df.columns.tolist())

    prompt = DESCRIPTIVE_EPI_PROMPT.format(
        data_preview=data_preview,
        columns=columns
    )

    try:
        response = generate(prompt)
        return response.strip()
    except Exception as e:
        return f"Model analysis failed: {e}"


def build_descriptive_epidemiology_tab():
    gr.Markdown(
        "### 📊 Descriptive Epidemiology\n"
        "Analyze **person, place, and time** using a line list (CSV) to understand outbreak patterns. "
        "This tool supports investigation planning and does not replace expert judgment."
    )

    csv_file = gr.File(
        label="Upload line list (CSV)",
        file_types=[".csv"]
    )

    analyze_btn = gr.Button("Run descriptive epidemiology")

    output = gr.Textbox(
        label="Descriptive epidemiology summary",
        lines=26,
        interactive=False
    )

    analyze_btn.click(
        fn=run_descriptive_epidemiology,
        inputs=csv_file,
        outputs=output
    )

    # =========================================================
    # ✅ ADDED SAVE BLOCK (nothing above was modified)
    # =========================================================

    save_btn = gr.Button("💾 Save this step")

    save_status = gr.Textbox(
        label="Save status",
        interactive=False
    )

    save_btn.click(
        fn=lambda csv_file, output:
            save_step(
                investigation_id=INVESTIGATION_ID,
                tab_name="Descriptive Epidemiology",
                user_inputs={
                    "line_list_file": csv_file.name if csv_file else "No file uploaded"
                },
                model_output=output
            ),
        inputs=[csv_file, output],
        outputs=save_status
    )
