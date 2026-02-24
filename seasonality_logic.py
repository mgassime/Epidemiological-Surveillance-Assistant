# seasonality_logic.py

import pandas as pd
from pathlib import Path
from data_service import (
    get_previous_weeks_cases,
    get_latest_available_year,
    load_historical_data,
    get_disease_id,
    HISTORICAL_FILE,
)

# -----------------------------------------------------
# File paths
# -----------------------------------------------------
BASE_DIR = Path(__file__).parent
CURRENT_WEEK_FILE = BASE_DIR / "current_week.xlsx"


def evaluate_seasonality(disease, current_week):
    """
    Seasonality logic:

    - Current week comes from snapshot file (current_week.xlsx)
    - Previous weeks come from historical file
    - Historical seasonal comparison uses ±2 weeks window
    """

    # -----------------------------------------------------
    # Validate week
    # -----------------------------------------------------
    if not current_week or int(current_week) <= 0:
        return {
            "status": "Invalid week",
            "reason": "Epidemiological week must be > 0."
        }

    current_week = int(current_week)

    # -----------------------------------------------------
    # Get latest historical year
    # -----------------------------------------------------
    latest_year = get_latest_available_year()

    if latest_year is None:
        return {
            "status": "Insufficient historical data",
            "reason": "No historical years available."
        }

    # -----------------------------------------------------
    # Resolve disease_id (STRICT ID-BASED MATCHING)
    # -----------------------------------------------------
    disease_id = get_disease_id(disease)

    if disease_id is None:
        return {
            "status": "Invalid disease",
            "reason": f"No disease_id found for '{disease}' in metadata."
        }

    disease_id_clean = str(disease_id).strip().upper()

    # =====================================================
    # 1️⃣ CURRENT WEEK (DIRECT SNAPSHOT READ)
    # =====================================================
    try:
        snapshot_df = pd.read_excel(CURRENT_WEEK_FILE)

        if "disease_id" not in snapshot_df.columns or "cases" not in snapshot_df.columns:
            return {
                "status": "Data error",
                "reason": "current_week.xlsx must contain 'disease_id' and 'cases'."
            }

        snapshot_df["disease_id"] = (
            snapshot_df["disease_id"]
            .astype(str)
            .str.strip()
            .str.upper()
        )

        snapshot_row = snapshot_df[
            snapshot_df["disease_id"] == disease_id_clean
        ]

        current_week_cases = (
            int(snapshot_row["cases"].sum())
            if not snapshot_row.empty
            else 0
        )

    except Exception as e:
        return {
            "status": "Data error",
            "reason": f"Error reading current_week.xlsx: {e}"
        }

    # =====================================================
    # 2️⃣ PREVIOUS WEEKS (HISTORICAL FILE)
    # =====================================================
    prev_weeks = get_previous_weeks_cases(
        disease=disease,
        current_week=current_week,
        year=latest_year,
        n=3,
    )

    current_total = sum(prev_weeks) + current_week_cases

    # =====================================================
    # 3️⃣ HISTORICAL SEASONAL COMPARISON
    # =====================================================
    xls = pd.ExcelFile(HISTORICAL_FILE)
    years = [int(y) for y in xls.sheet_names if y.isdigit()]

    historical_totals = []

    for year in years:
        if year == latest_year:
            continue

        df = load_historical_data(year)

        if "disease_id" not in df.columns:
            continue

        df["disease_id"] = (
            df["disease_id"]
            .astype(str)
            .str.strip()
            .str.upper()
        )

        row = df[df["disease_id"] == disease_id_clean]

        if row.empty:
            continue

        total = 0

        # ±2 week seasonal window
        for w in range(current_week - 2, current_week + 3):
            if 1 <= w <= 52:
                col = f"W{w}"
                if col in df.columns:
                    val = row.iloc[0][col]
                    if pd.notna(val):
                        total += int(val)

        historical_totals.append(total)

    if not historical_totals:
        return {
            "status": "Insufficient historical data",
            "reason": "No comparable seasonal windows found."
        }

    historical_avg = sum(historical_totals) / len(historical_totals)

    # =====================================================
    # 4️⃣ DECISION LOGIC
    # =====================================================
    # If within 20% of seasonal average → seasonal
    # If exceeds >20% → unusual

    if current_total <= historical_avg * 1.2:
        status = "Likely Seasonal Increase"
        reason = (
            f"Current 4-week total ({current_total}) is consistent with "
            f"historical seasonal average ({round(historical_avg, 2)})."
        )
    else:
        status = "Unusual Increase (Non-seasonal)"
        reason = (
            f"Current 4-week total ({current_total}) significantly exceeds "
            f"historical seasonal average ({round(historical_avg, 2)})."
        )

    return {
        "status": status,
        "reason": reason,
        "current_total": current_total,
        "historical_average": round(historical_avg, 2),
    }