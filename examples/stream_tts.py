"""Stream raw 24kHz PCM16 audio chunks from /v1/text-to-speech/{voice_id}/stream and save as WAV."""

import json
import urllib.request
import wave

BASE_URL = "http://localhost:8000"
VOICE_ID = "af_heart"

payload = json.dumps({
    "text": "Streaming audio reduces time to first sound. Each sentence plays as soon as it is ready.",
    "voice_settings": {"speed": 1.05},
    "blend_voice_id": "bm_george",
    "blend_ratio": 0.6,
}).encode("utf-8")

req = urllib.request.Request(
    f"{BASE_URL}/v1/text-to-speech/{VOICE_ID}/stream",
    data=payload,
    headers={"Content-Type": "application/json"},
    method="POST",
)

with urllib.request.urlopen(req) as resp, wave.open("streamed.wav", "wb") as wf:
    wf.setnchannels(1)
    wf.setsampwidth(2)  # 16-bit PCM
    wf.setframerate(24000)

    chunk_count = 0
    while True:
        chunk = resp.read(4096)
        if not chunk:
            break
        wf.writeframes(chunk)
        chunk_count += 1

print(f"Saved streamed.wav from {chunk_count} streamed chunks.")
