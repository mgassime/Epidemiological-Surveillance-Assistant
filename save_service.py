import json
from datetime import datetime
from pathlib import Path


SAVE_DIR = Path("saved_steps")
SAVE_DIR.mkdir(exist_ok=True)


def save_step(
    investigation_id: str,
    tab_name: str,
    user_inputs: dict,
    model_output: str
):
    record = {
        "timestamp": datetime.utcnow().isoformat(),
        "investigation_id": investigation_id,
        "tab": tab_name,
        "user_inputs": user_inputs,
        "model_output": model_output
    }

    file_path = SAVE_DIR / f"{investigation_id}.jsonl"

    with open(file_path, "a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")

    return f"Saved successfully to {file_path.name}"
