import gradio as gr
import json
from pathlib import Path

# ============================================================
# Configuration
# ============================================================

SAVE_DIR = Path("saved_steps")
SAVE_DIR.mkdir(exist_ok=True)

# ============================================================
# Helpers
# ============================================================

def normalize_selection(value):
    if isinstance(value, list):
        return value[0] if value else None
    return value


def list_investigations():
    files = sorted(f.name for f in SAVE_DIR.glob("*.jsonl"))
    return gr.update(choices=files, value=None)


def load_investigation(file_name):
    file_name = normalize_selection(file_name)

    if not file_name:
        return [], gr.update(choices=[], value=None), "No investigation selected."

    path = SAVE_DIR / file_name
    if not path.exists():
        return [], gr.update(choices=[], value=None), "File not found."

    records = []
    index = []

    with open(path, "r", encoding="utf-8") as f:
        for i, line in enumerate(f):
            try:
                r = json.loads(line)
            except json.JSONDecodeError:
                continue

            records.append(r)

            preview = (
                r.get("model_output", "")
                .replace("\n", " ")
                .strip()[:80]
            )

            index.append(
                f"{i + 1}. [{r.get('timestamp', 'NA')}] "
                f"{r.get('tab', 'Unknown')} — {preview}..."
            )

    return (
        records,
        gr.update(choices=index, value=None),
        f"Loaded {len(records)} saved steps."
    )


def view_item(records, index_item):
    index_item = normalize_selection(index_item)

    if not records or not index_item:
        return "No item selected."

    try:
        idx = int(index_item.split(".")[0]) - 1
        r = records[idx]
    except Exception:
        return "Invalid selection."

    return (
        f"🕒 Timestamp: {r.get('timestamp')}\n"
        f"📌 Tab: {r.get('tab')}\n\n"
        f"=== USER INPUTS ===\n"
        f"{json.dumps(r.get('user_inputs', {}), indent=2, ensure_ascii=False)}\n\n"
        f"=== MODEL OUTPUT ===\n"
        f"{r.get('model_output', '')}"
    )


def delete_investigation(file_name):
    file_name = normalize_selection(file_name)

    if not file_name:
        return (
            "No file selected.",
            gr.update(choices=[], value=None),
            [],
            gr.update(choices=[], value=None),
            ""
        )

    path = SAVE_DIR / file_name
    if path.exists():
        path.unlink()

    return (
        f"Deleted {file_name}",
        list_investigations(),
        [],
        gr.update(choices=[], value=None),
        ""
    )


def export_investigation(file_name):
    file_name = normalize_selection(file_name)

    if not file_name:
        return None, "No file selected."

    src = SAVE_DIR / file_name
    if not src.exists():
        return None, "File not found."

    export_path = SAVE_DIR / f"{file_name.replace('.jsonl', '')}_export.txt"

    with open(src, "r", encoding="utf-8") as f, open(export_path, "w", encoding="utf-8") as out:
        for line in f:
            try:
                r = json.loads(line)
            except json.JSONDecodeError:
                continue

            out.write("=" * 70 + "\n")
            out.write(f"Time: {r.get('timestamp')}\n")
            out.write(f"Tab: {r.get('tab')}\n\n")
            out.write("USER INPUTS:\n")
            out.write(json.dumps(r.get("user_inputs", {}), indent=2, ensure_ascii=False))
            out.write("\n\nMODEL OUTPUT:\n")
            out.write(r.get("model_output", ""))
            out.write("\n\n")

    return export_path, f"Exported to {export_path.name}"

# ============================================================
# UI
# ============================================================

def build_history_tab():
    gr.Markdown(
        "### 📜 Investigation History\n"
        "Browse, review, export, or delete saved investigation steps."
    )

    with gr.Row():
        investigation = gr.Dropdown(
            label="Select investigation",
            choices=[],
            allow_custom_value=False
        )
        refresh_btn = gr.Button("🔄 Refresh list")

    status = gr.Textbox(label="Status", interactive=False)

    records_state = gr.State([])

    history_index = gr.Radio(
        label="Saved steps",
        choices=[]
    )

    details = gr.Textbox(
        label="Selected step details",
        lines=22,
        interactive=False
    )

    refresh_btn.click(
        fn=list_investigations,
        outputs=investigation
    )

    investigation.change(
        fn=load_investigation,
        inputs=investigation,
        outputs=[records_state, history_index, status]
    )

    history_index.change(
        fn=view_item,
        inputs=[records_state, history_index],
        outputs=details
    )

    with gr.Row():
        delete_btn = gr.Button("🗑️ Delete investigation", variant="stop")
        export_btn = gr.Button("📤 Export investigation")

    export_file = gr.File(label="Exported file")

    delete_btn.click(
        fn=delete_investigation,
        inputs=investigation,
        outputs=[status, investigation, records_state, history_index, details]
    )

    export_btn.click(
        fn=export_investigation,
        inputs=investigation,
        outputs=[export_file, status]
    )
