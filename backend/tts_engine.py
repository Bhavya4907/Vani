"""
Local CPU-friendly Text-to-Speech (TTS) engine powered by Kokoro-82M (ONNX).

Why ONNX + Kokoro?
- Runs fast on standard CPUs (no paid GPU server needed).
- Apache-2.0 open weights, safe for commercial & open-source distribution.
- Supports chunked async streaming (low Time-To-First-Audio) and voice blending.
"""

import io
import os
import threading
import urllib.request
from typing import AsyncGenerator, Dict, List, Optional, Tuple

import numpy as np
import soundfile as sf

from config import (
    KOKORO_DIR,
    KOKORO_MODEL_PATH,
    KOKORO_MODEL_URL,
    KOKORO_VOICES_PATH,
    KOKORO_VOICES_URL,
)

# Kokoro voice ID prefixes: <lang_code><gender>_<name>
_LANG_PREFIX_MAP: Dict[str, Tuple[str, str]] = {
    "a": ("American English", "en-us"),
    "b": ("British English", "en-gb"),
    "e": ("Spanish", "es"),
    "f": ("French", "fr-fr"),
    "h": ("Hindi", "hi"),
    "i": ("Italian", "it"),
    "j": ("Japanese", "ja"),
    "p": ("Portuguese", "pt-br"),
    "z": ("Mandarin Chinese", "zh"),
}

_GENDER_MAP: Dict[str, str] = {
    "f": "female",
    "m": "male",
}


def _download_file(url: str, dest_path: str) -> None:
    """Download a file atomically using a temporary .part file."""
    os.makedirs(os.path.dirname(dest_path), exist_ok=True)
    tmp_path = f"{dest_path}.part"
    print(f"Downloading {os.path.basename(dest_path)} from {url}...")
    urllib.request.urlretrieve(url, tmp_path)
    os.replace(tmp_path, dest_path)
    print(f"Saved {dest_path}")


def ensure_kokoro_files() -> Tuple[str, str]:
    """Ensure Kokoro ONNX weights and voice embeddings exist locally."""
    if not os.path.exists(KOKORO_MODEL_PATH):
        _download_file(KOKORO_MODEL_URL, KOKORO_MODEL_PATH)
    if not os.path.exists(KOKORO_VOICES_PATH):
        _download_file(KOKORO_VOICES_URL, KOKORO_VOICES_PATH)
    return KOKORO_MODEL_PATH, KOKORO_VOICES_PATH


def parse_voice_metadata(voice_id: str) -> Dict[str, str]:
    """Infer readable name, accent/language, and gender from Kokoro voice ID."""
    parts = voice_id.split("_", 1)
    prefix = parts[0] if len(parts) == 2 else ""
    raw_name = parts[1] if len(parts) == 2 else voice_id
    display_name = raw_name.replace("-", " ").title()

    lang_code_char = prefix[:1]
    gender_char = prefix[1:2]
    accent, espeak_lang = _LANG_PREFIX_MAP.get(lang_code_char, ("English", "en-us"))
    gender = _GENDER_MAP.get(gender_char, "neutral")

    return {
        "voice_id": voice_id,
        "name": f"{display_name} ({accent})",
        "display_name": display_name,
        "gender": gender,
        "accent": accent,
        "lang": espeak_lang,
    }


def _float32_to_pcm16_bytes(audio: np.ndarray) -> bytes:
    """Convert normalized float32 [-1.0, 1.0] samples to little-endian PCM16 bytes."""
    clipped = np.clip(audio, -1.0, 1.0)
    return (clipped * 32767.0).astype("<i2").tobytes()


class TTSEngine:
    def __init__(self):
        from kokoro_onnx import Kokoro

        os.makedirs(KOKORO_DIR, exist_ok=True)
        model_path, voices_path = ensure_kokoro_files()
        self.kokoro = Kokoro(model_path, voices_path)
        self._voices_cache = [parse_voice_metadata(v) for v in self.kokoro.get_voices()]
        print(f"TTSEngine: Kokoro ONNX loaded with {len(self._voices_cache)} voices.")

    def list_voices(self) -> List[Dict[str, str]]:
        return self._voices_cache

    def has_voice(self, voice_id: str) -> bool:
        return voice_id in self.kokoro.voices

    def resolve_voice(
        self,
        voice_id: str,
        blend_voice_id: Optional[str] = None,
        blend_ratio: float = 0.5,
    ) -> Tuple[np.ndarray, str]:
        """
        Return the voice style tensor (single or blended) and default espeak language.
        """
        if not self.has_voice(voice_id):
            raise ValueError(f"Unknown voice_id '{voice_id}'.")

        base_meta = parse_voice_metadata(voice_id)
        style = self.kokoro.get_voice_style(voice_id)

        if blend_voice_id and blend_voice_id != voice_id:
            if not self.has_voice(blend_voice_id):
                raise ValueError(f"Unknown blend_voice_id '{blend_voice_id}'.")
            ratio = max(0.0, min(1.0, float(blend_ratio)))
            other_style = self.kokoro.get_voice_style(blend_voice_id)
            style = style * ratio + other_style * (1.0 - ratio)

        return style, base_meta["lang"]

    def synthesize(
        self,
        text: str,
        voice_id: str = "af_heart",
        speed: float = 1.0,
        lang: Optional[str] = None,
        blend_voice_id: Optional[str] = None,
        blend_ratio: float = 0.5,
    ) -> Tuple[bytes, int, float]:
        """
        Synthesize speech to an in-memory WAV byte buffer.
        Returns: (wav_bytes, sample_rate, duration_seconds)
        """
        cleaned = (text or "").strip()
        if not cleaned:
            raise ValueError("Text must not be empty.")

        speed = max(0.5, min(2.0, float(speed)))
        style, default_lang = self.resolve_voice(voice_id, blend_voice_id, blend_ratio)
        target_lang = lang or default_lang

        samples, sample_rate = self.kokoro.create(
            cleaned,
            voice=style,
            speed=speed,
            lang=target_lang,
        )
        duration = round(float(len(samples)) / float(sample_rate), 3)

        buf = io.BytesIO()
        sf.write(buf, samples, sample_rate, format="WAV", subtype="PCM_16")
        return buf.getvalue(), sample_rate, duration

    async def synthesize_stream_pcm(
        self,
        text: str,
        voice_id: str = "af_heart",
        speed: float = 1.0,
        lang: Optional[str] = None,
        blend_voice_id: Optional[str] = None,
        blend_ratio: float = 0.5,
    ) -> AsyncGenerator[bytes, None]:
        """
        Stream raw 16-bit PCM chunks (24kHz mono) as phoneme batches finish.
        """
        cleaned = (text or "").strip()
        if not cleaned:
            raise ValueError("Text must not be empty.")

        speed = max(0.5, min(2.0, float(speed)))
        style, default_lang = self.resolve_voice(voice_id, blend_voice_id, blend_ratio)
        target_lang = lang or default_lang

        async for chunk_samples, _sample_rate in self.kokoro.create_stream(
            cleaned,
            voice=style,
            speed=speed,
            lang=target_lang,
        ):
            yield _float32_to_pcm16_bytes(chunk_samples)


_tts_lock = threading.Lock()
_tts_instance: Optional[TTSEngine] = None


def get_tts_engine() -> TTSEngine:
    global _tts_instance
    if _tts_instance is None:
        with _tts_lock:
            if _tts_instance is None:
                _tts_instance = TTSEngine()
    return _tts_instance
