import gradio as gr
import pandas as pd
import matplotlib.pyplot as plt
import uuid
from pathlib import Path

from data_service import (
    get_disease_list,
    get_alert_definition,
    get_outbreak_definition,
    get_current_week_cases,
    get_previous_weeks_cases,
    get_latest_available_year,
    HISTORICAL_FILE,
    load_historical_data,
    get_disease_id,
)

from alert_outbreak_logic import evaluate_alert_outbreak
from model_client import generate
from seasonality_logic import evaluate_seasonality
from save_service import save_step

INVESTIGATION_ID = str(uuid.uuid4())


# ============================================================
# AI FUNCTIONS
# ============================================================

def generate_seasonality_ai_summary(
    disease,
    current_year,
    current_week,
    current_series,
    historical_series_dict,
    status,
):
    prompt = f"""
You are a senior epidemiological surveillance analyst.

Disease: {disease}
Current Year: {current_year}
Current Week: {current_week}
Deterministic Status: {status}

Current year weekly cases:
{current_series}

Historical seasonal comparison:
{historical_series_dict}

Interpret whether this aligns with expected seasonal transmission,
assess magnitude, and suggest surveillance actions.

Do NOT override deterministic status.
"""

    try:
        return generate(prompt).strip()
    except Exception as e:
        return f"[AI analysis failed: {e}]"

def generate_mini_weekly_summary(
    disease,
    total_cases_all,
    disease_cases,
    alert_status,
    seasonality_status,
):
    prompt = f"""
You are a public health surveillance officer preparing a short weekly situation brief.

This week total reported cases across all diseases: {total_cases_all}
Reported cases for {disease}: {disease_cases}

Alert/Outbreak status: {alert_status}
Seasonality status: {seasonality_status}

Write a concise 5–7 sentence weekly summary including:
1. Overall situation
2. Status of the selected disease
3. Whether current trend appears seasonal or unusual
4. Brief risk interpretation
5. Suggested next step

Keep it short and professional.
"""

    try:
        return generate(prompt).strip()
    except Exception as e:
        return f"[Mini report generation failed: {e}]"

# ============================================================
# ALERT CHECK
# ============================================================

def run_alert_outbreak_check(disease, current_week):
    if not disease:
        return "Please select a disease."

    if not current_week or current_week <= 0:
        return "Please enter valid week."

    current_cases = get_current_week_cases(disease)
    year = get_latest_available_year()

    previous_cases = get_previous_weeks_cases(
        disease=disease,
        current_week=int(current_week),
        year=year,
        n=3,
    )

    result = evaluate_alert_outbreak(
        disease=disease,
        C_current=current_cases,
        H_previous=previous_cases,
    )

    return (
        f"STATUS: {result['status']}\n\n"
        f"{result['reason']}\n"
        f"Current week cases: {current_cases}\n"
        f"Previous weeks cases: {previous_cases}"
    )


# ============================================================
# SEASONALITY CHECK (FULLY FIXED)
# ============================================================

def run_seasonality_check(disease, week):
    if not disease:
        return "Please select a disease.", None

    if not week or int(week) <= 0:
        return "Please enter valid week.", None

    week = int(week)

    result = evaluate_seasonality(disease, week)

    latest_year = get_latest_available_year()
    disease_id = get_disease_id(disease)

    if latest_year is None or disease_id is None:
        return "Insufficient data.", None

    disease_id_clean = str(disease_id).strip().upper()

    # -----------------------------------------------------
    # Read snapshot file directly
    # -----------------------------------------------------
    CURRENT_WEEK_FILE = Path(__file__).parent / "current_week.xlsx"

    snapshot_cases = 0
    try:
        snap = pd.read_excel(CURRENT_WEEK_FILE)
        if "disease_id" in snap.columns and "cases" in snap.columns:
            snap["disease_id"] = snap["disease_id"].astype(str).str.strip().str.upper()
            row = snap[snap["disease_id"] == disease_id_clean]
            if not row.empty:
                snapshot_cases = int(row["cases"].sum())
    except Exception:
        snapshot_cases = 0

    # -----------------------------------------------------
    # Prepare week range
    # -----------------------------------------------------
    week_range = list(range(week - 4, week + 1))
    week_range = [w for w in week_range if 1 <= w <= 52]

    xls = pd.ExcelFile(HISTORICAL_FILE)
    years = sorted([int(y) for y in xls.sheet_names if str(y).isdigit()])

    current_series = {}
    historical_series = {}

    for y in years:
        df = load_historical_data(y)

        if "disease_id" not in df.columns:
            continue

        df["disease_id"] = df["disease_id"].astype(str).str.strip().str.upper()
        row = df[df["disease_id"] == disease_id_clean]

        if row.empty:
            continue

        values = []
        for w in week_range:
            col = f"W{w}"
            if col in df.columns:
                v = row.iloc[0][col]
                values.append(int(v) if pd.notna(v) else 0)
            else:
                values.append(0)

        if y == latest_year:
            current_series = dict(zip(week_range, values))
        else:
            historical_series[y] = dict(zip(week_range, values))

    # Inject snapshot current week value
    if week in week_range:
        if not current_series:
            current_series = {w: 0 for w in week_range}
        current_series[week] = snapshot_cases

    # -----------------------------------------------------
    # AI
    # -----------------------------------------------------
    ai_text = generate_seasonality_ai_summary(
        disease,
        latest_year,
        week,
        current_series,
        historical_series,
        result["status"],
    )

    # -----------------------------------------------------
    # Plot
    # -----------------------------------------------------
    fig, ax = plt.subplots(figsize=(8, 4))

    for y, series in historical_series.items():
        ax.plot(
            week_range,
            [series.get(w, 0) for w in week_range],
            linestyle="--",
            alpha=0.6,
            label=str(y)
        )

    if current_series:
        ax.plot(
            week_range,
            [current_series.get(w, 0) for w in week_range],
            linewidth=2,
            label=f"{latest_year} (Current)"
        )

    ax.set_title(f"Seasonal Comparison — {disease}")
    ax.set_xlabel("Epi Week")
    ax.set_ylabel("Cases")
    ax.set_ylim(bottom=0)
    ax.legend()
    plt.tight_layout()

    output = (
        f"STATUS: {result['status']}\n\n"
        f"{result['reason']}\n\n"
        f"Snapshot current week cases: {snapshot_cases}\n\n"
        f"AI INTERPRETATION:\n{ai_text}"
    )

    return output, fig



# ============================================================
# UI BUILDER
# ============================================================

def build_alert_outbreak_tab():
    diseases = get_disease_list()

    gr.Markdown("### Alert & Outbreak Module")

    with gr.Tabs():

        with gr.Tab("Alert / Outbreak"):
            disease = gr.Dropdown(choices=diseases, label="Select Disease")
            week = gr.Number(label="Epi Week", precision=0, value=1)
            result_box = gr.Textbox(lines=15)

            btn = gr.Button("Evaluate Alert")
            btn.click(run_alert_outbreak_check, [disease, week], result_box)

        with gr.Tab("Seasonality Check"):
            disease2 = gr.Dropdown(choices=diseases, label="Select Disease")
            week2 = gr.Number(label="Epi Week", precision=0, value=1)
            result_box2 = gr.Textbox(lines=15)
            plot_box = gr.Plot()

            btn2 = gr.Button("Evaluate Seasonality")
            btn2.click(
                run_seasonality_check,
                [disease2, week2],
                [result_box2, plot_box],
            )

    gr.Markdown(
        "**Decision support only.** "
        "Model output does not replace official surveillance verification."
    )

    # =====================================================
    # 3️⃣ MINI WEEKLY REPORT
    # =====================================================
    with gr.Tab("Mini Weekly Report"):
        report_disease = gr.Dropdown(
            choices=diseases,
            label="Select Disease",
        )

        report_week = gr.Number(
            label="Epi Week",
            precision=0,
            value=1,
        )

        report_result = gr.Textbox(
            label="Weekly Mini Report",
            lines=18,
            interactive=False,
        )

        report_summary_short = gr.Textbox(
            label="Short Executive Summary (Reusable)",
            lines=4,
            interactive=False,
        )

        report_btn = gr.Button("Generate Weekly Report", variant="primary")

        def run_mini_report(disease, week):
            if not disease:
                return "Please select a disease.", ""

            if not week or int(week) <= 0:
                return "Please enter valid week.", ""

            week = int(week)

            # ---------------------------------------------
            # 1️⃣ Load current week snapshot
            # ---------------------------------------------
            CURRENT_WEEK_FILE = Path(__file__).parent / "current_week.xlsx"
            snap = pd.read_excel(CURRENT_WEEK_FILE)

            total_cases_all = int(snap["cases"].sum()) if "cases" in snap.columns else 0

            disease_id = get_disease_id(disease)
            disease_cases = 0

            if "disease_id" in snap.columns:
                snap["disease_id"] = snap["disease_id"].astype(str).str.strip().str.upper()
                row = snap[snap["disease_id"] == str(disease_id).strip().upper()]
                if not row.empty:
                    disease_cases = int(row["cases"].sum())

            # ---------------------------------------------
            # 2️⃣ Alert logic
            # ---------------------------------------------
            current_cases = get_current_week_cases(disease)
            year = get_latest_available_year()
            prev_cases = get_previous_weeks_cases(disease, week, year, n=3)

            alert_result = evaluate_alert_outbreak(
                disease=disease,
                C_current=current_cases,
                H_previous=prev_cases,
            )

            # ---------------------------------------------
            # 3️⃣ Seasonality logic
            # ---------------------------------------------
            season_result = evaluate_seasonality(disease, week)

            # ---------------------------------------------
            # 4️⃣ AI Mini Summary
            # ---------------------------------------------
            short_summary = generate_mini_weekly_summary(
                disease=disease,
                total_cases_all=total_cases_all,
                disease_cases=disease_cases,
                alert_status=alert_result["status"],
                seasonality_status=season_result["status"],
            )

            # ---------------------------------------------
            # 5️⃣ Structured Mini Report
            # ---------------------------------------------
            report_text = (
                f"WEEKLY SURVEILLANCE MINI REPORT (Week {week})\n"
                f"{'-'*50}\n\n"
                f"Total cases reported this week (all diseases): {total_cases_all}\n"
                f"{disease} cases this week: {disease_cases}\n\n"
                f"--- Alert / Outbreak Assessment ---\n"
                f"Status: {alert_result['status']}\n"
                f"{alert_result['reason']}\n\n"
                f"--- Seasonality Assessment ---\n"
                f"Status: {season_result['status']}\n"
                f"{season_result['reason']}\n\n"
                f"--- Executive Summary ---\n"
                f"{short_summary}"
            )

            return report_text, short_summary

        report_btn.click(
            run_mini_report,
            inputs=[report_disease, report_week],
            outputs=[report_result, report_summary_short],
        )