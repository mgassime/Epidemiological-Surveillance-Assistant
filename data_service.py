"""
data_service.py
----------------
Centralized data access layer for the surveillance system.

Key principles:
- Use disease_id as the PRIMARY key (never disease name)
- Current week file is a SNAPSHOT (no week column)
- Historical file is WIDE format (W1–W52)
- No UI, no Gradio, no business logic
"""

import pandas as pd
from pathlib import Path

# ============================================================
# File paths
# ============================================================
BASE_DIR = Path(__file__).parent

METADATA_FILE = BASE_DIR / "disease_metadata.xlsx"
CURRENT_WEEK_FILE = BASE_DIR / "current_week.xlsx"
HISTORICAL_FILE = BASE_DIR / "historical_timeseries.xlsx"

# ============================================================
# METADATA
# ============================================================
def load_metadata():
    return pd.read_excel(METADATA_FILE)


def get_disease_list():
    """
    Returns disease names for UI display.
    """
    df = load_metadata()
    return sorted(df["Disease"].dropna().unique().tolist())


def get_disease_id(disease):
    """
    Maps disease name → disease_id (stable join key).
    """
    df = load_metadata()
    row = df[df["Disease"] == disease]
    return None if row.empty else row.iloc[0]["disease_id"]


def get_alert_definition(disease):
    df = load_metadata()
    row = df[df["Disease"] == disease]
    return "" if row.empty else str(row.iloc[0]["alert_threshold"])


def get_outbreak_definition(disease):
    df = load_metadata()
    row = df[df["Disease"] == disease]
    return "" if row.empty else str(row.iloc[0]["outbreak_threshold"])

# ============================================================
# CURRENT WEEK DATA (SNAPSHOT FILE)
# ============================================================
def load_current_week_data():
    """
    Expected columns:
    - disease_id
    - disease_name (optional, not used for joins)
    - cases
    """
    return pd.read_excel(CURRENT_WEEK_FILE)


def get_current_week_cases(disease):
    """
    Returns total cases for the selected disease
    using disease_id matching.
    """
    df = load_current_week_data()
    disease_id = get_disease_id(disease)

    if disease_id is None:
        return 0

    if "disease_id" not in df.columns or "cases" not in df.columns:
        raise ValueError(
            f"current_week.xlsx must contain 'disease_id' and 'cases'. "
            f"Found: {list(df.columns)}"
        )

    row = df[df["disease_id"] == disease_id]

    if row.empty:
        return 0

    return int(row["cases"].sum())

# ============================================================
# HISTORICAL DATA (WIDE FORMAT: W1–W52)
# ============================================================
def load_historical_data(year):
    """
    Each year is a separate sheet.
    """
    return pd.read_excel(HISTORICAL_FILE, sheet_name=str(year))


def get_previous_weeks_cases(disease, current_week, year, n=3):
    """
    Extract cases for the previous n weeks from wide-format data.

    Example:
    current_week = 12
    → returns [W11, W10, W9]
    """
    df = load_historical_data(year)
    disease_id = get_disease_id(disease)

    if disease_id is None:
        return []

    if "disease_id" not in df.columns:
        raise ValueError(
            f"historical_timeseries.xlsx must contain 'disease_id'. "
            f"Found: {list(df.columns)}"
        )

    row = df[df["disease_id"] == disease_id]

    if row.empty:
        return []

    values = []
    for i in range(1, n + 1):
        col = f"W{current_week - i}"
        if col in df.columns:
            val = row.iloc[0][col]
            if pd.notna(val):
                values.append(int(val))

    return values

# ============================================================
# UTILITIES
# ============================================================
def get_latest_available_year():
    """
    Returns the most recent year available
    in historical_timeseries.xlsx.
    """
    xls = pd.ExcelFile(HISTORICAL_FILE)
    years = [int(y) for y in xls.sheet_names if y.isdigit()]
    return max(years) if years else None
