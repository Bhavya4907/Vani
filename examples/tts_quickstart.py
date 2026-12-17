"""Quickstart: synthesize speech using the ElevenLabs-compatible /v1 endpoint."""

import urllib.request
import json

BASE_URL = "http://localhost:8000"
VOICE_ID = "af_heart"

payload = json.dumps({
    "text": "Hello! This voice was synthesized 100 percent locally with zero cloud API fees.",
    "voice_settings": {"speed": 1.0},
}).encode("utf-8")

req = urllib.request.Request(
    f"{BASE_URL}/v1/text-to-speech/{VOICE_ID}",
    data=payload,
    headers={"Content-Type": "application/json"},
    method="POST",
)

with urllib.request.urlopen(req) as resp:
    wav_bytes = resp.read()
    with open("hello.wav", "wb") as f:
        f.write(wav_bytes)
    print(f"Saved hello.wav ({len(wav_bytes)} bytes, duration={resp.headers.get('X-Audio-Duration')}s)")
