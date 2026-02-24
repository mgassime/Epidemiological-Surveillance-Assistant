# ============================================================
# Batch case screening for suspected measles
# ============================================================

from model_client import generate

# -----------------------------
# CONFIG
# -----------------------------
DISEASE = "Measles"

CASE_DEFINITION = (
    "Any person with fever and maculopapular (non-vesicular) rash."
)

CASES = [
    "High fever, cough, conjunctivitis, maculopapular rash",
    "Acute watery diarrhea, vomiting, dehydration",
    "Mild sore throat, nasal congestion",
    "Severe headache, neck stiffness, photophobia",
    "Fever, jaundice, muscle pain",
    "Intermittent abdominal pain without fever",
    "Paralysis of one limb, fever",
    "General fatigue and mild joint pain",
    "Fever, hemorrhagic manifestations, shock",
    "Skin rash with itching, low-grade fever",
]

# -----------------------------
# Prompt builder (batch mode)
# -----------------------------
def build_prompt() -> str:
    cases_text = "\n".join(
        [f"{i+1}. {case}" for i, case in enumerate(CASES)]
    )

    return f"""
You are assisting with disease surveillance.

Selected disease:
{DISEASE}

Standard case definition:
{CASE_DEFINITION}

Below are 10 case summaries.

Task:
Identify which case numbers (if any) are suspected measles
based on the case definition.

Rules:
- Only list case numbers.
- If none match, say "None".
- Do not discuss other diseases.
- Do not add explanations.

Cases:
{cases_text}
""".strip()

# -----------------------------
# Runner
# -----------------------------
def run_batch_screening():
    prompt = build_prompt()

    print("=" * 70)
    print("PROMPT SENT TO MODEL:\n")
    print(prompt)
    print("\nMODEL RESPONSE:\n")

    try:
        response = generate(prompt)
        print(response.strip())
    except Exception as e:
        print(f"Model error: {e}")

    print("=" * 70)

# -----------------------------
# Entry point
# -----------------------------
if __name__ == "__main__":
    run_batch_screening()
