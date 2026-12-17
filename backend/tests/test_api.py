import io
import os
import sys
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pytest
import soundfile as sf
from fastapi.testclient import TestClient

os.environ["DISABLE_MODEL_PRELOAD"] = "true"

BACKEND_DIR = str(Path(__file__).resolve().parents[1])
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

import main  # noqa: E402
from routers.challenge import _normalize, _text_similarity  # noqa: E402
from tts_engine import parse_voice_metadata  # noqa: E402


class _FakeTTSEngine:
    def __init__(self):
        self._voices = [
            parse_voice_metadata("af_heart"),
            parse_voice_metadata("bm_george"),
        ]

    def list_voices(self):
        return self._voices

    def has_voice(self, voice_id: str) -> bool:
        return any(v["voice_id"] == voice_id for v in self._voices)

    def synthesize(
        self,
        text: str,
        voice_id: str = "af_heart",
        speed: float = 1.0,
        lang=None,
        blend_voice_id=None,
        blend_ratio: float = 0.5,
    ):
        if not self.has_voice(voice_id):
            raise ValueError(f"Unknown voice_id '{voice_id}'.")
        if blend_voice_id and not self.has_voice(blend_voice_id):
            raise ValueError(f"Unknown blend_voice_id '{blend_voice_id}'.")

        sr = 24000
        samples = np.zeros(sr // 2, dtype=np.float32)
        buf = io.BytesIO()
        sf.write(buf, samples, sr, format="WAV", subtype="PCM_16")
        return buf.getvalue(), sr, 0.5

    async def synthesize_stream_pcm(
        self,
        text: str,
        voice_id: str = "af_heart",
        speed: float = 1.0,
        lang=None,
        blend_voice_id=None,
        blend_ratio: float = 0.5,
    ):
        yield b"\x00\x00" * 1024
        yield b"\x01\x00" * 1024


class _FakeSTTEngine:
    backend = "faster-whisper"

    def transcribe(self, audio_path: str):
        return [{"start": 0.0, "end": 1.2, "text": "Hello local voice AI."}]


@pytest.fixture
def client():
    with TestClient(main.app) as c:
        yield c


def test_health_and_root(client):
    r_health = client.get("/health")
    assert r_health.status_code == 200
    assert r_health.json() == {"status": "ok"}

    r_root = client.get("/")
    assert r_root.status_code == 200
    data = r_root.json()
    assert data["status"] == "running"
    assert "text_to_speech" in data["features"]
    assert "elevenlabs_v1_compat" in data["features"]


def test_v1_models(client):
    r = client.get("/v1/models")
    assert r.status_code == 200
    model_ids = [m["model_id"] for m in r.json()["models"]]
    assert "kokoro-v1.0" in model_ids


def test_parse_voice_metadata():
    us = parse_voice_metadata("af_heart")
    assert us["accent"] == "American English"
    assert us["gender"] == "female"
    assert us["lang"] == "en-us"

    uk = parse_voice_metadata("bm_george")
    assert uk["accent"] == "British English"
    assert uk["gender"] == "male"
    assert uk["lang"] == "en-gb"


def test_v1_voices_and_tts(client):
    fake_tts = _FakeTTSEngine()
    with patch("routers.tts.get_tts_engine", return_value=fake_tts):
        rv = client.get("/v1/voices")
        assert rv.status_code == 200
        assert len(rv.json()["voices"]) == 2

        rt = client.post(
            "/v1/text-to-speech/af_heart",
            json={"text": "Testing local voice.", "voice_settings": {"speed": 1.1}},
        )
        assert rt.status_code == 200
        assert rt.headers["content-type"].startswith("audio/wav")
        assert rt.headers["x-sample-rate"] == "24000"
        assert rt.content[:4] == b"RIFF"

        rb = client.post(
            "/api/tts/synthesize",
            json={
                "text": "Blended voice test.",
                "voice_id": "af_heart",
                "blend_voice_id": "bm_george",
                "blend_ratio": 0.4,
            },
        )
        assert rb.status_code == 200
        assert rb.content[:4] == b"RIFF"

        bad = client.post(
            "/v1/text-to-speech/nonexistent_voice",
            json={"text": "Should fail."},
        )
        assert bad.status_code == 400


def test_v1_stream_tts(client):
    fake_tts = _FakeTTSEngine()
    with patch("routers.tts.get_tts_engine", return_value=fake_tts):
        r = client.post(
            "/v1/text-to-speech/af_heart/stream",
            json={"text": "Streaming chunks."},
        )
        assert r.status_code == 200
        assert r.headers["x-sample-rate"] == "24000"
        assert len(r.content) == 4096

        bad = client.post(
            "/v1/text-to-speech/missing_voice/stream",
            json={"text": "Should fail."},
        )
        assert bad.status_code == 400


def test_v1_speech_to_text(client):
    buf = io.BytesIO()
    sf.write(buf, np.zeros(16000, dtype=np.float32), 16000, format="WAV")
    buf.seek(0)

    def _copy_wav(src, dst):
        with open(src, "rb") as f_in, open(dst, "wb") as f_out:
            f_out.write(f_in.read())

    with (
        patch("routers.tts.convert_to_wav", side_effect=_copy_wav),
        patch("transcription_engine.get_transcription_engine", return_value=_FakeSTTEngine()),
    ):
        r = client.post(
            "/v1/speech-to-text",
            files={"file": ("sample.wav", buf.getvalue(), "audio/wav")},
        )
        assert r.status_code == 200
        body = r.json()
        assert body["text"] == "Hello local voice AI."
        assert body["backend"] == "faster-whisper"


def test_challenge_text_similarity():
    assert _normalize("The Purple Tiger!") == ["the", "purple", "tiger"]
    assert _text_similarity("The purple tiger jumps", "the purple tiger jumps") == 1.0
    assert _text_similarity("The purple tiger jumps", "completely different words") < 0.5
