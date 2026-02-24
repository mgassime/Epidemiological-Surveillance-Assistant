# ============================================================
# Alert & Outbreak Logic Engine
# ============================================================
# This file contains PURE LOGIC ONLY
# No UI, no Gradio, no self-imports
# ============================================================

# ------------------------------------------------------------
# Helper utilities
# ------------------------------------------------------------
def mean(values):
    return sum(values) / len(values) if values else 0


# ------------------------------------------------------------
# Disease-specific logic
# ------------------------------------------------------------
def evaluate_cholera(C_current, H_previous):
    H_mean = mean(H_previous)

    alert = C_current >= 2 * H_mean if H_mean > 0 else False
    outbreak = C_current >= 6

    if outbreak:
        status = "Outbreak"
        reason = (
            f"Outbreak threshold met: {C_current} cases ≥ 6 in one location."
        )
    elif alert:
        status = "Alert"
        reason = (
            f"Alert threshold met: current cases ({C_current}) "
            f"are at least double the previous 3-week average ({H_mean:.1f})."
        )
    else:
        status = "Normal"
        reason = "No alert or outbreak thresholds met."

    return {
        "status": status,
        "alert_triggered": alert,
        "outbreak_triggered": outbreak,
        "reason": reason,
    }


def evaluate_bloody_diarrhea(C_current):
    alert = C_current >= 3
    outbreak = C_current >= 6

    if outbreak:
        status = "Outbreak"
        reason = f"Outbreak threshold met: {C_current} cases ≥ 6 in one location."
    elif alert:
        status = "Alert"
        reason = f"Alert threshold met: {C_current} cases ≥ 3 in one location."
    else:
        status = "Normal"
        reason = "No alert or outbreak thresholds met."

    return {
        "status": status,
        "alert_triggered": alert,
        "outbreak_triggered": outbreak,
        "reason": reason,
    }


def evaluate_hemorrhagic_fever(C_current):
    alert = C_current >= 1
    outbreak = C_current >= 6

    if outbreak:
        status = "Outbreak"
        reason = (
            f"Outbreak threshold met: cluster of {C_current} cases ≥ 6 in one location."
        )
    elif alert:
        status = "Alert"
        reason = "Alert threshold met: at least one case detected."
    else:
        status = "Normal"
        reason = "No cases detected."

    return {
        "status": status,
        "alert_triggered": alert,
        "outbreak_triggered": outbreak,
        "reason": reason,
    }


def evaluate_measles(C_current):
    alert = C_current >= 1
    outbreak = C_current >= 3

    if outbreak:
        status = "Outbreak"
        reason = (
            f"Outbreak threshold met: {C_current} clinical cases clustered in one location."
        )
    elif alert:
        status = "Alert"
        reason = "Alert threshold met: at least one suspected measles case detected."
    else:
        status = "Normal"
        reason = "No cases detected."

    return {
        "status": status,
        "alert_triggered": alert,
        "outbreak_triggered": outbreak,
        "reason": reason,
    }


def evaluate_afp(C_current, confirmed_current=None):
    alert = C_current >= 1
    outbreak = confirmed_current is not None and confirmed_current >= 1

    if outbreak:
        status = "Outbreak"
        reason = "Outbreak threshold met: at least one confirmed poliomyelitis case."
    elif alert:
        status = "Alert"
        reason = "Alert threshold met: at least one suspected AFP case detected."
    else:
        status = "Normal"
        reason = "No AFP cases detected."

    return {
        "status": status,
        "alert_triggered": alert,
        "outbreak_triggered": outbreak,
        "reason": reason,
    }


# ------------------------------------------------------------
# Dispatcher (THIS is what UI imports)
# ------------------------------------------------------------
def evaluate_alert_outbreak(
    disease,
    C_current,
    H_previous=None,
    confirmed_current=None,
):
    H_previous = H_previous or []
    disease = disease.lower()

    if disease == "suspected cholera":
        return evaluate_cholera(C_current, H_previous)

    elif disease == "bloody diarrhea":
        return evaluate_bloody_diarrhea(C_current)

    elif disease == "hemorrhagic fevers":
        return evaluate_hemorrhagic_fever(C_current)

    elif disease == "suspected measles":
        return evaluate_measles(C_current)

    elif "acute flaccid paralysis" in disease:
        return evaluate_afp(C_current, confirmed_current)

    else:
        return {
            "status": "Unknown",
            "alert_triggered": False,
            "outbreak_triggered": False,
            "reason": "No alert logic defined for this disease.",
        }
