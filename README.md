# 🦠 Epidemiological Surveillance Assistant

A lightweight, end-to-end **decision-support app for routine disease surveillance**: it combines **deterministic epidemiological rules** (alerts, outbreak checks, trend ratios, seasonality) with **local AI interpretation** (via Ollama + MedGemma) to generate **mini surveillance briefs** and actionable investigation guidance.

> ⚠️ **Decision-support only.** All outputs must be reviewed by a qualified surveillance focal point before action.

---

## What this notebook contains

The attached notebook (`Epidemiological_Surveillance_Assistant.ipynb`) includes:
- A **Gradio multi-tab UI launcher** (single-page app).
- Core modules / logic for:
  - Alert & outbreak checks
  - Seasonality assessment
  - Basic dashboards and comparisons
  - Google Trends fetch + keyword management + daily summaries
  - Investigation workflow support and step saving
- Local AI calls to **Ollama** (model: `medgemma`) for summaries and narrative reports.

---

## Key Features (by tab)

### 1) Case Definition Screening
- Paste a case description → screen against a selected disease case definition.
- Keeps AI prompts **blinded** where appropriate (avoid anchoring bias).

### 2) Alert & Outbreak Checker
- Deterministic evaluation based on metadata thresholds.
- Optional AI explanation to produce **surveillance-ready text**.

### 3) Confirm Diagnosis (Blinded Review)
- Supports structured interpretation of clinical narratives without suggesting a diagnosis first.

### 4) Investigation Support
- Converts field observations into investigation hypotheses and next steps.

### 5) Develop Hypotheses
- Helps formalize plausible sources, transmission settings, and risk factors.

### 6) Descriptive Epidemiology
- Guides time/place/person summaries for rapid field analysis.

### 7) Data Dashboard
- Compares current week vs recent baseline (ratio + trend text).

### 8) Google Trends
- Manage keyword lists (CSV/JSON).
- Fetch Google Trends signals (via `pytrends`).
- Aggregate and summarize daily interest.
- Generate AI interpretation of spikes as **digital syndromic signals** (verification required).

### 9) Control & Prevention Measures
- Suggests evidence-aligned response options (triage + communications + WASH/vector steps).

### 10) Response Readiness
- Scores readiness areas and highlights gaps for response planning.

### 11) History
- Stores investigation steps and outputs to a local JSONL log.

### 12) Settings
- Configure model endpoint/settings and app behavior.

---

## Architecture (conceptual)

```mermaid
flowchart LR
  A[Weekly surveillance inputs<br/>cases + epi week] --> B[Deterministic logic layer<br/>thresholds, ratios, seasonality]
  C[Digital signals<br/>Google Trends keywords] --> B
  B --> D[AI interpretation layer<br/>Ollama/MedGemma]
  D --> E[Mini reports + guidance]
  B --> E
  E --> F[Gradio UI<br/>tabs + exports]
  E --> G[History store<br/>saved_steps/*.jsonl]
```

**Design principle:** keep deterministic public-health logic separate from AI narrative generation.

---

## Requirements

### System
- Python **3.9+** (recommended: 3.10/3.11)
- (Optional but recommended) **Ollama** installed and running locally

### Python packages
Minimum set inferred from the notebook:
- `gradio`
- `pandas`
- `numpy`
- `matplotlib`
- `plotly`
- `requests`
- `pytrends`
- `openpyxl` (Excel I/O)

---

## Quick Start

### 1) Create environment & install deps
```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/Mac: source .venv/bin/activate

pip install -U pip
pip install gradio pandas numpy matplotlib plotly requests pytrends openpyxl
```

### 2) Start Ollama (local AI)
Make sure Ollama is serving locally:
```bash
ollama serve
```

Pull and test the model (if needed):
```bash
ollama pull medgemma
ollama run medgemma "Hello"
```

### 3) Run the notebook
Open and run:
- `Epidemiological_Surveillance_Assistant.ipynb`

In Jupyter / VS Code:
- Run cells in order.
- The **Gradio app** launches on port **7862** by default.

If your notebook contains the `if __name__ == "__main__": ... app.launch(...)` cell, the UI will be available at:
- `http://localhost:7862`

---

## Input data files (expected schemas)

The notebook references these files (place them in the same directory as the notebook unless you change `BASE_DIR`).

### `disease_metadata.xlsx`
**Required columns:**
- `disease_id` (stable ID / code)
- `Disease` (display name)
- `case_definition`
- `alert_threshold`
- `outbreak_threshold`

### `current_week.xlsx`
Snapshot for the current reporting week.
**Required columns:**
- `disease_id`
- `cases`

> Note: The notebook logic assumes this file is a snapshot **without** a week column.

### `historical_timeseries.xlsx`
Wide-format historical weekly time series.
- Each year is a **separate sheet** named like `"2024"`, `"2025"`, etc.
- Each sheet must include:
  - `disease_id`
  - `W1` … `W52`

### Google Trends keyword files
- `trends_keywords.csv` and/or `trends_keywords.json`  
- Output is merged into: `merged_trends_data.csv` (then can be aggregated daily)

---

## Offline vs Online mode

### Offline (recommended default)
- Deterministic surveillance logic runs fully offline.
- AI interpretation runs **locally** via Ollama (`medgemma`).
- No patient identifiers required; works best with **aggregated weekly counts**.

### Online (optional)
- If you adapt `model_client.py`, you can point generation to a hosted model/API.
- Keep prompts **stateless** and avoid sending prior conversation history unless explicitly needed.

---

## Ensuring **stateless** model calls (important)

If you want **each request treated as independent**, ensure your client:
- Uses `/api/generate` (stateless by default), **or**
- Uses `/api/chat` but sends **only a single user message**, without appending history, **and**
- Does **not** reuse or resend any `context` returned by Ollama.

In other words: **do not store chat history** unless you intentionally want conversation memory.

---

## Outputs & saved history

Investigation steps can be saved to:
- `saved_steps/<investigation_id>.jsonl`

Each record includes:
- timestamp
- tab name
- user inputs
- model output

---

## Privacy & governance notes

- Designed primarily for **aggregated counts** (weekly cases) and **public digital signals** (Trends).
- If you add line lists, apply:
  - data minimization
  - access controls
  - de-identification
  - secure storage
- Do not treat model outputs as medical diagnosis or final epidemiological confirmation.

---

## Troubleshooting

### “Model keeps using previous context”
- Switch to `/api/generate` or reset `messages` each request.
- Ensure you are not passing Ollama `context` back into the next request.

### Google Trends returns zeros / sparse data
- Low-volume regions/terms can return limited signal.
- Use symptom-based Arabic keywords and broader terms to increase sensitivity.

### Port already in use (7862)
- Change:
  - `server_port=7862` → another port (e.g., 7863)

---

## Roadmap ideas (optional)
- Lag/correlation evaluation: compare Trends spikes vs reported cases (1–2 week lag).
- Syndromic clustering: group keywords into dengue-like / cholera-like / measles-like sets.
- Automated anomaly detection with rolling baseline + thresholds.
- Exportable weekly bulletin (PDF/Word) with citations and charts.

---

## License
Add your preferred license here (MIT/Apache-2.0/etc.).
