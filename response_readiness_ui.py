import gradio as gr
import model_client
from response_readiness import score_readiness


def build_response_readiness_tab():
    """
    Response Readiness Self-Check tab
    """

    gr.Markdown("### Response Readiness Self-Check")
    gr.Markdown(
        "Assess preparedness for outbreak response. "
        "Scoring is rule-based. The model is used only for explanation."
    )

    questions = [
        "Are standard case definitions available?",
        "Is routine reporting timely?",
        "Is a surveillance focal point assigned?",
        "Can cases be verified within 48 hours?",
        "Are trained response staff available?",
        "Are response SOPs available and known?",
        "Are essential medicines and PPE available?",
        "Is transport available for field teams?",
        "Is a coordination mechanism active?",
        "Are partners informed and engaged?"
    ]

    answers = [
        gr.Radio(
            label=q,
            choices=["yes", "partial", "no"],
            value="no"
        )
        for q in questions
    ]

    notes = gr.Textbox(
        label="Field notes (optional)",
        lines=4
    )

    rule_output = gr.Textbox(
        label="Rule-Based Readiness Result",
        lines=10,
        interactive=False
    )

    model_output = gr.Textbox(
        label="Model Explanation (optional)",
        lines=10,
        interactive=False
    )

    readiness_state = gr.State(None)

    # -------------------------------------------------
    # Rule-based readiness check
    # -------------------------------------------------

    def run_rules(*vals):
        responses = dict(zip(questions, vals))
        result = score_readiness(responses)

        text = (
            f"STATUS: {result['status']}\n"
            f"SCORE: {result['percent']}%\n\n"
        )

        for d, v in result["domains"].items():
            text += f"{d}: {v['percent']}%\n"

        return text, result

    gr.Button("Run Readiness Check").click(
        fn=run_rules,
        inputs=answers,
        outputs=[rule_output, readiness_state]
    )

    # -------------------------------------------------
    # Submit to model for explanation
    # -------------------------------------------------

    def submit_to_model(readiness, field_notes):
        if readiness is None:
            return "Please run the readiness check first."

        weak_domains = [
            d for d, v in readiness["domains"].items()
            if v["percent"] < 50
        ]

        prompt = f"""
You are assisting a disease surveillance team.

Response Readiness Assessment:

Overall status: {readiness['status']}
Overall score: {readiness['percent']}%

Domain scores:
{readiness['domains']}

Weak domains:
{', '.join(weak_domains) if weak_domains else 'None'}

Field notes:
{field_notes}

Tasks:
1. Explain why this readiness level was assigned
2. Summarize the main gaps
3. Give one practical recommendation per weak domain

Keep the response short, factual, and non-speculative.
"""

        return model_client.generate(prompt)

    gr.Button("Submit to Model for Explanation").click(
        fn=submit_to_model,
        inputs=[readiness_state, notes],
        outputs=model_output
    )
