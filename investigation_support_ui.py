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


INVESTIGATION_SUPPORT_PROMPT = """
You are a public health field support assistant.

Observation or finding:
{observation}

Task:
Provide general public health guidance related to this observation.

Guidance style:
- Interpret what may be relevant from a public health perspective
- Mention possible risks or concerns
- Suggest practical next steps to consider
- Avoid diagnosis or clinical treatment
- Keep advice general and field-oriented
"""


def run_investigation_support(observation: str, image):
    """
    Image is accepted in the UI for future use,
    but NOT sent to the model (text-only for now).
    """

    if not observation:
        return "⚠️ Please enter an observation or finding."

    prompt = INVESTIGATION_SUPPORT_PROMPT.format(
        observation=observation.strip()
    )

    try:
        response = generate(prompt)
        return response.strip()

    except Exception as e:
        return f"Model support failed: {e}"


def build_investigation_support_tab():
    gr.Markdown(
        "### 🧭 General Investigation Support\n"
        "Use this tab during field investigations to get **general public health guidance** "
        "based on observations. Image upload is optional and will be enabled for analysis in a future update.\n\n"
        "**This tool supports decision-making and does not replace expert judgment.**"
    )

    observation = gr.Textbox(
        label="Observation or finding",
        placeholder=(
            "Describe what you observed in the field.\n\n"
            "Examples:\n"
            "- Child with widespread skin rash\n"
            "- Open water source near households\n"
            "- Poor waste disposal around health facility\n"
            "- Multiple children absent from school with fever"
        ),
        lines=6
    )

    image = gr.Image(
        label="Attach image (optional – analysis coming later)",
        type="filepath"
    )

    run_btn = gr.Button("Get general public health guidance")

    # ✅ Clear, persistent output area
    output = gr.Textbox(
        label="Model Guidance Output",
        lines=14,
        interactive=False
    )

    run_btn.click(
        fn=run_investigation_support,
        inputs=[observation, image],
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
        fn=lambda observation, image, result:
            save_step(
                investigation_id=INVESTIGATION_ID,
                tab_name="Investigation Support",
                user_inputs={
                    "observation": observation,
                    "image_attached": "Yes" if image else "No"
                },
                model_output=result
            ),
        inputs=[observation, image, output],
        outputs=save_status
    )
