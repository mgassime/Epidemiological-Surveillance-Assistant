# develop_hypotheses_ui.py

import gradio as gr
from model_client import generate
from save_service import save_step
import uuid


# One investigation/session ID (shared across tabs in this session)
INVESTIGATION_ID = str(uuid.uuid4())


DEVELOP_HYPOTHESES_PROMPT = """
You are a public health field investigation assistant.

Signal / problem statement:
{signal}

Time & place:
{time_place}

Population affected:
{population}

Clinical picture (syndrome / symptoms):
{clinical}

Known exposures / observations (if any):
{exposures}

Lab / RDT info (if any):
{lab_info}

Constraints / context (if any):
{constraints}

Task:
Develop hypotheses to explain this event.

Output format:
1) Brief situation summary (1–3 lines)
2) Primary hypothesis (most likely) + why
3) Up to 3 alternative hypotheses
4) For each hypothesis:
   - Supporting clues
   - Clues against / red flags
   - Key missing information to collect
   - How to test quickly (field steps)
5) Top 5 most informative questions to ask next
6) Suggested next actions (today, next 48 hours)

Rules:
- Do not invent facts, exposures, or lab results not provided.
- Focus on investigation actions, not treatment.
- Keep it practical and concise.
"""


def run_develop_hypotheses(signal, time_place, population, clinical, exposures, lab_info, constraints):
    if not signal or len(signal.strip()) < 10:
        return "⚠️ Please enter a clear signal/problem statement (at least 10 characters)."

    prompt = DEVELOP_HYPOTHESES_PROMPT.format(
        signal=signal.strip(),
        time_place=time_place.strip() if time_place else "Not provided",
        population=population.strip() if population else "Not provided",
        clinical=clinical.strip() if clinical else "Not provided",
        exposures=exposures.strip() if exposures else "Not provided",
        lab_info=lab_info.strip() if lab_info else "Not provided",
        constraints=constraints.strip() if constraints else "Not provided",
    )

    try:
        response = generate(prompt)
        return response.strip()
    except Exception as e:
        return f"Model support failed: {e}"


def build_develop_hypotheses_tab():
    gr.Markdown(
        "### 🧠 Develop Hypotheses\n"
        "Turn an alert/outbreak signal into a set of testable hypotheses and an investigation plan. "
        "This tool supports decision-making and does not replace expert judgment."
    )

    with gr.Row():
        with gr.Column(scale=1):
            signal = gr.Textbox(
                label="Signal / problem statement (required)",
                placeholder="e.g., Increase in acute watery diarrhea in Village X over the last 5 days",
                lines=3
            )
            time_place = gr.Textbox(label="Time & place (optional)", lines=2)
            population = gr.Textbox(label="Population affected (optional)", lines=2)
            clinical = gr.Textbox(label="Clinical picture (optional)", lines=3)
            exposures = gr.Textbox(label="Known exposures / observations (optional)", lines=3)
            lab_info = gr.Textbox(label="Lab / RDT info (optional)", lines=2)
            constraints = gr.Textbox(label="Constraints / context (optional)", lines=2)

            run_btn = gr.Button("Generate hypotheses")

        with gr.Column(scale=1):
            output = gr.Textbox(
                label="Hypotheses & investigation plan",
                lines=22,
                interactive=False
            )

    run_btn.click(
        fn=run_develop_hypotheses,
        inputs=[signal, time_place, population, clinical, exposures, lab_info, constraints],
        outputs=output
    )

    # ---- SAVE BLOCK (reusable pattern) ----
    save_btn = gr.Button("💾 Save this step")
    save_status = gr.Textbox(label="Save status", interactive=False)

    save_btn.click(
        fn=lambda signal, time_place, population, clinical, exposures, lab_info, constraints, output:
            save_step(
                investigation_id=INVESTIGATION_ID,
                tab_name="Develop Hypotheses",
                user_inputs={
                    "signal": signal,
                    "time_place": time_place,
                    "population": population,
                    "clinical": clinical,
                    "exposures": exposures,
                    "lab_info": lab_info,
                    "constraints": constraints,
                },
                model_output=output
            ),
        inputs=[signal, time_place, population, clinical, exposures, lab_info, constraints, output],
        outputs=save_status
    )
