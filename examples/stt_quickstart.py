"""Transcribe an audio file using the local /v1/speech-to-text endpoint."""

import sys
import httpx

BASE_URL = "http://localhost:8000"
AUDIO_PATH = sys.argv[1] if len(sys.argv) > 1 else "hello.wav"

with open(AUDIO_PATH, "rb") as f:
    resp = httpx.post(
        f"{BASE_URL}/v1/speech-to-text",
        files={"file": (AUDIO_PATH, f, "audio/wav")},
        timeout=120.0,
    )

resp.raise_for_status()
print(resp.json())
