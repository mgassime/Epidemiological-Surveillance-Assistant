# data_dashboard_ui.py

import gradio as gr
import matplotlib.pyplot as plt

from data_service import (
    get_disease_list,
    get_current_week_cases,
    get_previous_weeks_cases,
    get_latest_available_year,
    get_alert_definition,
    get_outbreak_definition,
)


def run_data_dashboard(disease, current_week):
    """
    Trend-focused dashboard using centralized data_service.
    """

    # ---- Current week ----
    current_cases = get_current_week_cases(disease)

    # ---- Historical ----
    year = get_latest_available_year()
    prev_cases = get_previous_weeks_cases(
        disease=disease,
        current_week=current_week,
        year=year,
        n=5
    )

    if not prev_cases:
        trend_text = "No historical data available for comparison."
        ratio_text = "N/A"
        avg = None
    else:
        avg = sum(prev_cases) / len(prev_cases)
        ratio_text = (
            round(current_cases / avg, 2)
            if avg > 0 else "N/A"
        )

        if avg == 0 and current_cases > 0:
            trend_text = (
                "Cases detected after a period of zero reporting. "
                "This may represent a new signal."
            )
        elif avg and current_cases > avg * 1.5:
            trend_text = (
                "Current cases are notably higher than recent weeks "
                "and may represent an unusual increase."
            )
        else:
            trend_text = (
                "Current cases are within the range observed in recent weeks."
            )

    # ---- Metadata (display only) ----
    alert_def = get_alert_definition(disease)
    outbreak_def = get_outbreak_definition(disease)

    meta_text = (
        f"Alert definition: {alert_def}\n"
        f"Outbreak definition: {outbreak_def}"
    )

    # ---- Simple chart ----
    fig = None
    if prev_cases:
        weeks = list(range(current_week - len(prev_cases), current_week))
        values = prev_cases

        plt.figure()
        plt.plot(weeks, values, marker="o")
        plt.scatter(current_week, current_cases)
        plt.xlabel("Week")
        plt.ylabel("Cases")
        plt.title("Recent trend with current week")
        fig = plt.gcf()

    summary = (
        f"Current week cases: {current_cases}\n"
        f"Recent average (last {len(prev_cases)} weeks): "
        f"{round(avg, 1) if avg is not None else 'N/A'}\n"
        f"Ratio (current / recent average): {ratio_text}"
    )

    return fig, summary, trend_text, meta_text


def build_data_tab():
    gr.Markdown(
        "### 📊 Data Dashboard\n"
        "Trend-based comparison of the current week against recent history. "
        "This view helps identify unusual increases and decide where to investigate next."
    )

    diseases = get_disease_list()

    disease_selector = gr.Dropdown(
        label="Select disease",
        choices=diseases
    )

    current_week = gr.Number(
        label="Current epidemiological week",
        value=1,
        precision=0
    )

    run_btn = gr.Button("Update dashboard")

    trend_plot = gr.Plot(label="Recent trend")
    summary_box = gr.Textbox(
        label="Numeric comparison",
        interactive=False
    )
    interpretation_box = gr.Textbox(
        label="Interpretation",
        interactive=False
    )
    meta_box = gr.Textbox(
        label="Disease definitions",
        interactive=False,
        lines=4
    )

    run_btn.click(
        fn=run_data_dashboard,
        inputs=[disease_selector, current_week],
        outputs=[trend_plot, summary_box, interpretation_box, meta_box]
    )
