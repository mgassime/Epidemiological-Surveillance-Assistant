"""
model_client.py
Single-file, switchable model client

Supports:
- Ollama (local) – text + image (correct multimodal format)
- LM Studio (local, OpenAI-compatible) – text only (image ignored)
Future: cloud / HAI-DEF
"""

import requests
import base64
from typing import Optional

# ============================================================
# SELECT BACKEND (CHANGE THIS ONLY)
# ============================================================

# BACKEND = "lmstudio"
BACKEND = "ollama"

# ============================================================
# COMMON SETTINGS
# ============================================================

TIMEOUT_SEC = 120
TEMPERATURE = 0.3

# ============================================================
# OLLAMA CONFIG
# ============================================================

OLLAMA_BASE_URL = "http://localhost:11434"
OLLAMA_MODEL = "medgemma"  # must be vision-capable for image support

# ============================================================
# LM STUDIO CONFIG
# ============================================================

LMSTUDIO_BASE_URL = "http://192.168.1.34:1234"
LMSTUDIO_MODEL = "ewaast-medgemma-1.5-4b"

# ============================================================
# PUBLIC API (USED BY ALL OTHER FILES)
# ============================================================

def generate(prompt: str, image_path: Optional[str] = None) -> str:
    """
    Unified generation function.

    - Text-only: behaves exactly as before
    - Text + image: image is included ONLY if provided
    """

    if BACKEND == "ollama":
        return _generate_ollama(prompt, image_path)

    if BACKEND == "lmstudio":
        # LM Studio currently supports text-only
        return _generate_lmstudio(prompt)

    raise RuntimeError(f"Unsupported BACKEND: {BACKEND}")

# ============================================================
# BACKEND IMPLEMENTATIONS
# ============================================================

def _generate_ollama(prompt: str, image_path: Optional[str] = None) -> str:
    """
    Ollama multimodal request (CORRECT FORMAT).

    - content: text only
    - images: optional list of base64 images
    """

    message = {
        "role": "user",
        "content": prompt
    }

    if image_path:
        try:
            with open(image_path, "rb") as f:
                image_b64 = base64.b64encode(f.read()).decode("utf-8")

            # Ollama expects images as a separate field
            message["images"] = [image_b64]

        except Exception as e:
            # Fail safely: continue as text-only
            print(f"[WARN] Image loading failed, continuing text-only: {e}")

    resp = requests.post(
        f"{OLLAMA_BASE_URL}/api/chat",
        json={
            "model": OLLAMA_MODEL,
            "messages": [message],
            "stream": False,
            "options": {"temperature": TEMPERATURE},
        },
        timeout=TIMEOUT_SEC,
    )

    resp.raise_for_status()
    return resp.json()["message"]["content"]


def _generate_lmstudio(prompt: str) -> str:
    """
    LM Studio (OpenAI-compatible, text-only).
    """

    resp = requests.post(
        f"{LMSTUDIO_BASE_URL}/v1/chat/completions",
        json={
            "model": LMSTUDIO_MODEL,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": TEMPERATURE,
        },
        timeout=TIMEOUT_SEC,
    )

    resp.raise_for_status()
    return resp.json()["choices"][0]["message"]["content"]

# ============================================================
# QUICK LOCAL TEST
# ============================================================

if __name__ == "__main__":
    print(generate("Explain malaria briefly in surveillance terms."))
