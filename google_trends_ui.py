import gradio as gr
import pandas as pd
from pytrends.request import TrendReq
from pathlib import Path
import json
import re
import time
import plotly.express as px

# 1. FIX PANDAS WARNING
# This stops the FutureWarnings from spamming your terminal when PyTrends fetches data
pd.set_option('future.no_silent_downcasting', True)

# Try to import the custom model client, provide a fallback if missing
try:
    from model_client import generate
except ImportError:
    def generate(prompt):
        return (
            "Model client not found. This is a dummy response.\n"
            "Please ensure 'model_client.py' exists and has a 'generate' function.\n\n"
            f"Received prompt length: {len(prompt)}"
        )

# ==========================================================
# CONSTANTS & CONFIG
# ==========================================================
BASE_DIR = Path(__file__).parent
KEYWORDS_CSV = BASE_DIR / "trends_keywords.csv"
KEYWORDS_JSON = BASE_DIR / "trends_keywords.json"
MERGED_OUTPUT_FILE = BASE_DIR / "merged_trends_data.csv"

DISEASES = [
    "Measles",
    "Dengue",
    "Cholera",
    "Acute Flaccid Paralysis",
    "Hemorrhagic Fever"
]

LANGUAGES = ["English", "Arabic", "French", "Spanish"]

# Custom Timeframe Mapping
TIMEFRAME_MAP = {
    "Past 3 Days": "now 3-d",
    "Past 7 Days (1 Week)": "now 7-d",
    "Past 14 Days (2 Weeks)": "now 14-d"
}

# ==========================================================
# Default keyword library
# ==========================================================
DEFAULT_KEYWORDS = {
    "Measles": {
        "English": ["measles", "rash", "fever", "measles symptoms", "red spots"],
        "Arabic": ["حصبة", "طفح جلدي", "حرارة", "أعراض الحصبة", "بقع حمراء"],
        "French": ["rougeole", "éruption cutanée", "fièvre", "symptômes rougeole", "rougeurs"],
        "Spanish": ["sarampión", "sarpullido", "fiebre", "síntomas sarampión", "manchas rojas"],
    },
    "Dengue": {
        "English": ["dengue", "dengue fever", "joint pain", "low platelets", "eye pain"],
        "Arabic": ["حمى الضنك", "ألم المفاصل", "نقص الصفائح", "أعراض حمى الضنك", "ألم العين"],
        "French": ["dengue", "forte fièvre", "douleurs articulaires", "saignement", "douleur yeux"],
        "Spanish": ["dengue", "fiebre alta", "dolor articular", "sangrado", "dolor ojos"],
    },
    "Cholera": {
        "English": ["cholera", "watery diarrhea", "vomiting", "dehydration", "rice water stool"],
        "Arabic": ["كوليرا", "إسهال مائي", "قيء", "جفاف", "براز مائي"],
        "French": ["choléra", "diarrhée aqueuse", "vomissements", "déshydratation", "eau de riz"],
        "Spanish": ["cólera", "diarrea acuosa", "vómitos", "deshidratación", "heces agua arroz"],
    },
    "Acute Flaccid Paralysis": {
        "English": ["acute flaccid paralysis", "sudden weakness", "floppy limbs", "child paralysis", "weak legs"],
        "Arabic": ["شلل رخو", "ضعف مفاجئ", "ارتخاء الأطراف", "شلل الأطفال", "ضعف الساقين"],
        "French": ["paralysie flasque", "faiblesse soudaine", "paralysie soudaine", "membres mous", "polio"],
        "Spanish": ["parálisis flácida", "debilidad repentina", "parálisis repentina", "miembros flácidos", "polio"],
    },
    "Hemorrhagic Fever": {
        "English": ["hemorrhagic fever", "bleeding", "viral hemorrhagic fever", "gum bleeding", "nose bleed"],
        "Arabic": ["حمى نزفية", "نزيف", "حمى مع نزيف", "نزيف اللثة", "نزيف الأنف"],
        "French": ["fièvre hémorragique", "saignement", "fièvre avec saignement", "saignement nez", "virus"],
        "Spanish": ["fiebre hemorrágica", "sangrado", "fiebre con sangrado", "sangrado nariz", "virus"],
    },
}

# ==========================================================
# Store helpers
# ==========================================================
def _ensure_store_exists():
    if KEYWORDS_CSV.exists() and KEYWORDS_JSON.exists():
        return

    rows = []
    for disease in DISEASES:
        for lang in LANGUAGES:
            kws = DEFAULT_KEYWORDS.get(disease, {}).get(lang, [])
            rows.append({
                "disease": disease,
                "language": lang,
                "keywords": ", ".join(kws)
            })

    df = pd.DataFrame(rows)
    df.to_csv(KEYWORDS_CSV, index=False, encoding="utf-8-sig")

    json_obj = {}
    for disease in DISEASES:
        json_obj[disease] = {}
        for lang in LANGUAGES:
            kws = DEFAULT_KEYWORDS.get(disease, {}).get(lang, [])
            json_obj[disease][lang] = kws

    KEYWORDS_JSON.write_text(json.dumps(json_obj, ensure_ascii=False, indent=2), encoding="utf-8")

def _load_store_df() -> pd.DataFrame:
    _ensure_store_exists()
    if not KEYWORDS_CSV.exists():
        return pd.DataFrame(columns=["disease", "language", "keywords"])
    df = pd.read_csv(KEYWORDS_CSV, dtype=str, encoding="utf-8-sig")
    df["keywords"] = df["keywords"].fillna("")
    return df

def _save_store_df(df: pd.DataFrame):
    df.to_csv(KEYWORDS_CSV, index=False, encoding="utf-8-sig")
    json_obj = {}
    for disease in DISEASES:
        json_obj[disease] = {}
        for lang in LANGUAGES:
            row = df[(df["disease"] == disease) & (df["language"] == lang)]
            kws_str = row.iloc[0]["keywords"] if not row.empty else ""
            kws = [k.strip() for k in kws_str.split(",") if k.strip()]
            json_obj[disease][lang] = kws
    KEYWORDS_JSON.write_text(json.dumps(json_obj, ensure_ascii=False, indent=2), encoding="utf-8")

def _get_keywords_for(disease: str, language: str) -> str:
    if not disease:
        return ""
    
    df = _load_store_df()
    row = df[(df["disease"] == disease) & (df["language"] == language)]
    
    out_kws = []
    if not row.empty:
        raw_text = str(row.iloc[0]["keywords"])
        kws = [k.strip() for k in raw_text.split(",") if k.strip()]
        seen = set()
        for k in kws:
            if k.lower() not in seen:
                out_kws.append(k)
                seen.add(k.lower())

    out_kws = out_kws[:5]
    return ", ".join(out_kws)

def _update_keywords_for(disease: str, language: str, keywords_text: str) -> str:
    df = _load_store_df()
    cleaned = keywords_text.replace("\n", ",").replace(";", ",")
    cleaned = re.sub(r"\s*,\s*", ", ", cleaned.strip())
    cleaned = re.sub(r"\s+", " ", cleaned)

    mask = (df["disease"] == disease) & (df["language"] == language)
    if mask.any():
        df.loc[mask, "keywords"] = cleaned
    else:
        new_row = pd.DataFrame([{
            "disease": disease,
            "language": language,
            "keywords": cleaned
        }])
        df = pd.concat([df, new_row], ignore_index=True)

    _save_store_df(df)
    return f"Saved keywords for {disease} ({language})."

def detect_statistical_anomaly(df):
    anomalies = []
    if len(df) < 3:
        return "Not enough days of data for baseline anomaly detection."
    
    for col in df.columns:
        if col == 'date': continue
        
        series = df[col]
        mean_val = series.mean()
        std_val = series.std()
        latest_val = series.iloc[-1]
        
        if std_val > 0 and (latest_val - mean_val) > (2 * std_val):
            anomalies.append(f"🔴 '{col}' spiked to {latest_val} (Avg: {mean_val:.1f})")
            
    if anomalies:
        return "🚨 Anomalies Detected (Z-Score > 2):\n" + "\n".join(anomalies)
    else:
        return "✅ No statistical anomalies detected today."

def plot_merged_trends(df):
    plot_df = df.reset_index()
    melted_df = plot_df.melt(id_vars=['date'], var_name='Keyword', value_name='Search Interest')
    
    fig = px.line(
        melted_df, 
        x='date', 
        y='Search Interest', 
        color='Keyword', 
        markers=True,
        title='Disease Surveillance: Interactive Trend Line'
    )
    return fig

def process_ai_summary_pipeline():
    if not MERGED_OUTPUT_FILE.exists():
        return None, "❌ Data missing.", "❌ Error: Merged data file not found."
        
    try:
        raw_df = pd.read_csv(MERGED_OUTPUT_FILE)
        if 'date' not in raw_df.columns:
            return None, "Error", "❌ 'date' column missing."
            
        # Parse dates
        raw_df['date'] = pd.to_datetime(raw_df['date']).dt.date
        
        # 2. CRITICAL FIX: Clean the data thoroughly before doing math!
        # Google trends sometimes returns "<1" as a string instead of a 0. 
        # This breaks average calculation and graphing.
        for col in raw_df.columns:
            if col != 'date':
                raw_df[col] = raw_df[col].astype(str).str.replace('<1', '0') # fix string issue
                raw_df[col] = pd.to_numeric(raw_df[col], errors='coerce').fillna(0) # force number

        # Safely group and sum now that everything is strictly numeric
        daily_summary = raw_df.groupby('date').sum()
        
        daily_summary = daily_summary.loc[:, (daily_summary != 0).any(axis=0)]
        
        if daily_summary.empty:
            return None, "No data", "No significant trend data."

        fig = plot_merged_trends(daily_summary)
        anomaly_text = detect_statistical_anomaly(daily_summary)
        
        compact_csv = daily_summary.to_csv()
        
        prompt = f"""
You are a digital epidemiology specialist.

Statistical Pre-analysis:
{anomaly_text}

Daily Aggregated Trends:
{compact_csv}

Provide:
- A medical interpretation of the statistical anomalies.
- Possible diseases to monitor.
- Actionable recommendations for public health intervention.

Keep it concise and focus only on the significant numbers.
"""
        ai_summary = generate(prompt)
        
        return fig, anomaly_text, ai_summary
        
    except Exception as e:
        return None, "Error processing", f"❌ Error: {str(e)}"

# ==========================================================
# Trends fetch
# ==========================================================
def _fetch_trends(keywords: str, country: str, timeframe_label: str) -> pd.DataFrame:
    try:
        timeframe_code = TIMEFRAME_MAP.get(timeframe_label, "now 7-d")
        kw_list = [k.strip() for k in (keywords or "").split(",") if k.strip()]
        
        if not kw_list:
            return pd.DataFrame({"error": ["No keywords provided."]})

        if len(kw_list) > 5:
            kw_list = kw_list[:5]

        pytrends = TrendReq(hl='en-US', tz=360)
        pytrends.build_payload(kw_list, timeframe=timeframe_code, geo=country, cat=45)

        df = pytrends.interest_over_time()
        
        if df.empty:
            return pd.DataFrame({"warning": ["No data returned from Google Trends."]})

        # CRITICAL FIX 2: Stop <1 values right at the source
        df = df.replace('<1', 0)

        df = df.reset_index()
        if 'isPartial' in df.columns:
            df = df.drop(columns=['isPartial'])

        return df

    except Exception as e:
        return pd.DataFrame({"error": [f"API Error: {str(e)}"]})


# ==========================================================
# Merge Logic
# ==========================================================
def add_to_merge_queue(current_df, queue_list):
    if current_df is None or current_df.empty or "error" in current_df.columns:
        return queue_list, "❌ Cannot add empty or error data."
    queue_list.append(current_df.copy())
    return queue_list, f"✅ Added to queue. Total items: {len(queue_list)}"

def merge_and_save(queue_list):
    if not queue_list:
        return "❌ Queue is empty."

    try:
        final_df = queue_list[0]
        
        for i in range(1, len(queue_list)):
            next_df = queue_list[i]
            if 'date' in final_df.columns and 'date' in next_df.columns:
                final_df = pd.merge(final_df, next_df, on='date', how='outer', suffixes=(f'_{i}', f'_{i+1}'))
            else:
                final_df = pd.concat([final_df, next_df], axis=1)

        if 'date' in final_df.columns:
            final_df = final_df.sort_values('date')

        final_df.to_csv(MERGED_OUTPUT_FILE, index=False)
        return f"✅ Saved merged file to:\n{MERGED_OUTPUT_FILE}\n(Rows: {len(final_df)})"

    except Exception as e:
        return f"❌ Error merging: {str(e)}"

def clear_queue():
    return [], "🗑️ Queue cleared."


# ==========================================================
# Compare Data
# ==========================================================
def compare_data(trends_text: str, cases_text: str) -> str:
    try:
        if not trends_text or not cases_text:
            return "❌ Error: Both data inputs are required."
        
        prompt = f"""
You are a digital epidemiology specialist.
Compare the following Google Trends data with reported disease cases:

**Trends Data:**
{trends_text}

**Reported Cases Data:**
{cases_text}

Provide:
- Correlation between trends peaks and case reporting
- Potential lead/lag patterns
- Predictive insights
- Data quality observations

Keep analysis concise and evidence-based.
"""
        return generate(prompt)
    except Exception as e:
        return f"❌ Error comparing data: {str(e)}"

# ==========================================================
# UI Builder
# ==========================================================
def build_google_trends_tab():
    _ensure_store_exists()

    with gr.Blocks() as demo_component:
        merge_queue_state = gr.State([])

        with gr.Tabs():
            with gr.Tab("📈 Trends Explorer"):
                gr.Markdown("### Fetch Data")
                with gr.Row():
                    with gr.Column(scale=1):
                        disease_select = gr.Dropdown(DISEASES, multiselect=False, label="Select Disease (Single)", value="Measles")
                        language_select = gr.Dropdown(LANGUAGES, label="Language", value="Arabic")
                        country_input = gr.Textbox(label="Country Code", value="YE")
                        timeframe_input = gr.Dropdown(list(TIMEFRAME_MAP.keys()), value="Past 7 Days (1 Week)", label="Timeframe")
                        load_btn = gr.Button("1. Load Keywords")
                    
                    with gr.Column(scale=2):
                        keywords_box = gr.Textbox(label="Keywords (Strict Limit: 5)", lines=4, interactive=False, info="Auto-limited to top 5 from library.")
                        fetch_btn = gr.Button("2. Fetch Trends", variant="primary")
                
                trends_output = gr.Dataframe(label="Current Fetch Results")

                gr.Markdown("### 3. Merge & Save Results")
                with gr.Row():
                    add_merge_btn = gr.Button("⬇️ Add Current Result to Merge Queue")
                    clear_merge_btn = gr.Button("🗑️ Clear Queue")
                    save_merge_btn = gr.Button("💾 Merge Queue & Save Locally", variant="secondary")
                
                merge_status = gr.Textbox(label="Merge Status", lines=2)

                def load_keywords_ui(disease, language):
                    return _get_keywords_for(disease, language)

                load_btn.click(load_keywords_ui, inputs=[disease_select, language_select], outputs=keywords_box)
                disease_select.change(load_keywords_ui, [disease_select, language_select], keywords_box)
                language_select.change(load_keywords_ui, [disease_select, language_select], keywords_box)

                fetch_btn.click(_fetch_trends, inputs=[keywords_box, country_input, timeframe_input], outputs=trends_output)
                add_merge_btn.click(add_to_merge_queue, inputs=[trends_output, merge_queue_state], outputs=[merge_queue_state, merge_status])
                clear_merge_btn.click(clear_queue, outputs=[merge_queue_state, merge_status])
                save_merge_btn.click(merge_and_save, inputs=[merge_queue_state], outputs=merge_status)

            with gr.Tab("🛠️ Keyword Editor"):
                with gr.Row():
                    edit_disease = gr.Dropdown(DISEASES, label="Disease", value="Measles")
                    edit_language = gr.Dropdown(LANGUAGES, label="Language", value="Arabic")
                edit_box = gr.Textbox(label="Keywords (comma separated)", lines=6)
                with gr.Row():
                    load_one_btn = gr.Button("Load Current")
                    save_one_btn = gr.Button("Save")
                status = gr.Textbox(label="Status", interactive=False)

                def load_one(d, l): return _get_keywords_for(d, l)
                load_one_btn.click(load_one, [edit_disease, edit_language], edit_box)
                save_one_btn.click(_update_keywords_for, [edit_disease, edit_language, edit_box], status)

            with gr.Tab("🧠 AI Summary"):
                gr.Markdown("### Auto-Summarize & Visual Analytics\nThis pipeline visualizes the trends, detects statistical anomalies (Z-Score > 2), and feeds everything to the MedGemma AI.")
                with gr.Row():
                    summary_btn = gr.Button("Generate Visuals & AI Summary", variant="primary")
                trend_plot = gr.Plot(label="Interactive Trend Analysis")
                with gr.Row():
                    with gr.Column(scale=1):
                        anomaly_output = gr.Textbox(label="Statistical Anomaly Engine", lines=12)
                    with gr.Column(scale=2):
                        summary_output = gr.Textbox(label="MedGemma AI Interpretation", lines=12)

                summary_btn.click(process_ai_summary_pipeline, inputs=[], outputs=[trend_plot, anomaly_output, summary_output])

            with gr.Tab("📊 Compare"):
                with gr.Row():
                    t_in = gr.Textbox(label="Trends Data", lines=6)
                    c_in = gr.Textbox(label="Reported Cases", lines=6)
                comp_btn = gr.Button("Analyze")
                comp_out = gr.Textbox(label="Result", lines=8)
                comp_btn.click(compare_data, [t_in, c_in], comp_out)

    return demo_component

if __name__ == "__main__":
    with gr.Blocks() as demo:
        gr.Markdown("# Google Trends Analysis Tool")
        build_google_trends_tab()
    demo.launch()