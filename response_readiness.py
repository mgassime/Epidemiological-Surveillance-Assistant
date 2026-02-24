"""
Response Readiness Self-Check
-----------------------------
Rule-based readiness scoring with optional AI explanation support.
The model NEVER decides readiness; it only explains results.
"""

# ============================================================
# 1. Configuration
# ============================================================

DOMAINS = {
    "Detection": [
        "Are standard case definitions available?",
        "Is routine reporting timely?"
    ],
    "Verification": [
        "Is a surveillance focal point assigned?",
        "Can cases be verified within 48 hours?"
    ],
    "Response Capacity": [
        "Are trained response staff available?",
        "Are response SOPs available and known?"
    ],
    "Logistics": [
        "Are essential medicines and PPE available?",
        "Is transport available for field teams?"
    ],
    "Coordination": [
        "Is a coordination mechanism active?",
        "Are partners informed and engaged?"
    ]
}

SCORE_MAP = {
    "yes": 2,
    "partial": 1,
    "no": 0
}

# ============================================================
# 2. Rule-based scoring (NO AI)
# ============================================================

def score_readiness(responses: dict):
    """
    responses = {
        question: "yes" | "partial" | "no"
    }
    """

    domain_results = {}
    total_score = 0
    max_score = 0

    for domain, questions in DOMAINS.items():
        domain_score = 0
        domain_max = len(questions) * 2

        for q in questions:
            answer = responses.get(q, "no").lower()
            domain_score += SCORE_MAP.get(answer, 0)

        percent = round((domain_score / domain_max) * 100, 1)

        domain_results[domain] = {
            "score": domain_score,
            "max": domain_max,
            "percent": percent
        }

        total_score += domain_score
        max_score += domain_max

    overall_percent = round((total_score / max_score) * 100, 1)

    if overall_percent >= 80:
        status = "READY"
    elif overall_percent >= 50:
        status = "PARTIALLY READY"
    else:
        status = "NOT READY"

    return {
        "status": status,
        "total_score": total_score,
        "max_score": max_score,
        "percent": overall_percent,
        "domains": domain_results
    }

# ============================================================
# 3. Model explanation helper (OPTIONAL)
# ============================================================

def explain_readiness_with_model(model, readiness_result, field_notes=""):
    """
    The model:
    - Explains the score
    - Highlights gaps
    - Suggests practical actions
    """

    weak_domains = [
        d for d, v in readiness_result["domains"].items()
        if v["percent"] < 50
    ]

    prompt = f"""
You are assisting a disease surveillance team.

Overall readiness status: {readiness_result['status']}
Overall score: {readiness_result['percent']}%

Weak domains: {", ".join(weak_domains) if weak_domains else "None"}

Field notes:
{field_notes}

Explain clearly:
1. Why this readiness level was assigned
2. Key gaps identified
3. One practical recommendation per weak domain

Keep the response short, factual, and non-speculative.
"""

    return model.generate(prompt)

# ============================================================
# 4. Example usage (can be removed in production)
# ============================================================

if __name__ == "__main__":

    responses = {
        "Are standard case definitions available?": "yes",
        "Is routine reporting timely?": "partial",
        "Is a surveillance focal point assigned?": "yes",
        "Can cases be verified within 48 hours?": "no",
        "Are trained response staff available?": "partial",
        "Are response SOPs available and known?": "yes",
        "Are essential medicines and PPE available?": "partial",
        "Is transport available for field teams?": "no",
        "Is a coordination mechanism active?": "yes",
        "Are partners informed and engaged?": "partial"
    }

    notes = "Staff available but need refresher training. PPE limited and transport unavailable."

    readiness = score_readiness(responses)

    print("STATUS:", readiness["status"])
    print("SCORE:", readiness["percent"], "%")

    # If a model is available:
    # explanation = explain_readiness_with_model(model, readiness, notes)
    # print(explanation)
