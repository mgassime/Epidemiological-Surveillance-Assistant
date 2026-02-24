import gradio as gr
from model_client import generate  # existing model client

# ============================================================
# ✅ ADDED imports for save logic
# ============================================================
from save_service import save_step
import uuid

# ============================================================
# ✅ ADDED investigation/session ID
# ============================================================
INVESTIGATION_ID = str(uuid.uuid4())


# ============================================================
# Model call: Blinded diagnostic reasoning (with DIFFERENTIALS)
# ============================================================
def run_blinded_case_review(case_text, image):
    if not case_text or len(case_text.strip()) < 20:
        return "Please enter sufficient case details (history, symptoms, examination, laboratory results, etc.)."

    prompt = f"""
You are a medical decision-support assistant.

A public health or clinical officer is investigating a SINGLE case.

Based ONLY on the information provided below:

1. Identify the MOST PROBABLE diagnosis.
2. List up to TWO additional reasonable differential diagnoses, if applicable.
3. Explain the key findings that support the most probable diagnosis.
4. Briefly explain why the alternative diagnoses are less likely.
5. Highlight important missing information that would help confirmation.

IMPORTANT RULES:
- Do NOT assume a diagnosis unless supported by the data.
- Do NOT provide treatment recommendations.
- Do NOT mention multiple unrelated cases.
- Do NOT replace laboratory or specialist confirmation.
- If information is insufficient, state that clearly.

Case details:
{case_text}
"""

    try:
        # Text-only call (image reserved for future vision-enabled client)
        response = generate(prompt)
        return response.strip()

    except Exception as e:
        return f"Model assessment failed: {e}"


# ============================================================
# UI builder (imported by UI.py)
# ============================================================
def build_confirm_diagnosis_tab():
    gr.Markdown("### Case Diagnostic Review (Blinded)")
    gr.Markdown(
        """
**Instructions for use:**
- Submit **ONE case only**
- Do **NOT** mention a suspected diagnosis
- Include all relevant information: history, symptoms, examination, labs, exposure, vaccination
- Attach an image only if relevant (image analysis will be enabled later)

**Tip for better assessment:**  
Include fever–rash sequence, eye symptoms (conjunctivitis), respiratory symptoms, vaccination status, and exposure history.

This tool provides **decision support only**.
"""
    )

    case_text = gr.Textbox(
        label="Case Details (one case only)",
        placeholder=(
            "Enter full case information here:\n"
            "- Age / sex\n"
            "- Symptoms and onset (sequence matters)\n"
            "- Examination findings\n"
            "- Laboratory results\n"
            "- Exposure or travel history\n"
            "- Vaccination status\n"
        ),
        lines=10,
    )

    image = gr.Image(
        label="Attach image (optional)",
        type="pil",
    )

    assess_btn = gr.Button("Assess Case")

    output = gr.Textbox(
        label="Model Diagnostic Assessment",
        lines=18,
        interactive=False,
    )

    assess_btn.click(
        fn=run_blinded_case_review,
        inputs=[case_text, image],
        outputs=output,
    )

    # ============================================================
    # ✅ ADDED SAVE BLOCK (nothing above was modified)
    # ============================================================

    save_btn = gr.Button("💾 Save this step")

    save_status = gr.Textbox(
        label="Save status",
        interactive=False,
    )

    save_btn.click(
        fn=lambda case_text, image, result:
            save_step(
                investigation_id=INVESTIGATION_ID,
                tab_name="Confirm Diagnosis",
                user_inputs={
                    "case_text": case_text,
                    "image_attached": "Yes" if image is not None else "No",
                },
                model_output=result
            ),
        inputs=[case_text, image, output],
        outputs=save_status,
    )

    gr.Markdown(
        "**Disclaimer:** This output is for decision support only and does not "
        "replace clinical judgment, laboratory confirmation, or specialist consultation."
    )
