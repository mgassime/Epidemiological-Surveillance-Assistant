import gradio as gr
from model_client import generate

# ============================================================
# ✅ ADDED imports for save logic
# ============================================================
from save_service import save_step
import uuid

# ============================================================
# ✅ ADDED investigation/session ID
# ============================================================
INVESTIGATION_ID = str(uuid.uuid4())


CONTROL_PREVENTION_PROMPT = """
You are a public health decision support assistant.

Disease: {disease}
General context: {general_context}

Specific situation (if any):
{specific_context}

Task:
Provide control and prevention measures for this disease.

Rules:
- Always give general control and prevention measures first.
- If a specific situation is provided, give practical instructions ONLY for that situation.
- Focus on public health actions, not clinical treatment.
- Assume low-resource settings unless stated otherwise.
- Be clear, practical, and concise.

Output format:
1. General control and prevention measures
2. Situation-specific instructions (only if applicable)
"""


def generate_control_prevention(
    disease: str,
    general_context: str,
    specific_context: str
) -> str:
    if not disease or not general_context:
        return "Please provide at least the disease name and general context."

    if not specific_context.strip():
        specific_context = "None"

    prompt = CONTROL_PREVENTION_PROMPT.format(
        disease=disease.strip(),
        general_context=general_context.strip(),
        specific_context=specific_context.strip()
    )

    return generate(prompt)


def build_control_prevention_tab():
    gr.Markdown(
        "### 🛡️ Control & Prevention Measures\n"
        "Decision support for surveillance focal points. "
        "Outputs support action planning and **do not replace national guidelines**."
    )

    with gr.Row():
        disease = gr.Textbox(
            label="Disease name",
            placeholder="e.g. Cholera, Measles, Dengue"
        )

    general_context = gr.Textbox(
        label="General context",
        placeholder="e.g. Outbreak in rural district with limited WASH services",
        lines=3
    )

    specific_context = gr.Textbox(
        label="Specific situation (optional)",
        placeholder=(
            "Optional: describe a specific issue\n"
            "e.g. household water treatment, IDP camp, refusal of chlorinated water"
        ),
        lines=4
    )

    generate_btn = gr.Button("Generate control & prevention guidance")

    output = gr.Markdown()

    generate_btn.click(
        fn=generate_control_prevention,
        inputs=[disease, general_context, specific_context],
        outputs=output
    )

    # ============================================================
    # ✅ ADDED SAVE BLOCK (nothing above was modified)
    # ============================================================

    save_btn = gr.Button("💾 Save this step")

    save_status = gr.Textbox(
        label="Save status",
        interactive=False
    )

    save_btn.click(
        fn=lambda disease, general_context, specific_context, result:
            save_step(
                investigation_id=INVESTIGATION_ID,
                tab_name="Control & Prevention",
                user_inputs={
                    "disease": disease,
                    "general_context": general_context,
                    "specific_context": specific_context,
                },
                model_output=result
            ),
        inputs=[disease, general_context, specific_context, output],
        outputs=save_status
    )
