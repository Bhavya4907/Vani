"""
Text-to-Speech API routes:
1. /v1/... — Drop-in ElevenLabs-style endpoints (voices list, sync TTS, chunked streaming).
2. /api/tts/... — App routes used by the React TTS Studio.
"""

import asyncio
import os
import re
import time
import uuid
from typing import Optional

from fastapi import APIRouter, File, Form, HTTPException, Response, UploadFile
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from config import UPLOAD_DIR, WHISPER_MODEL_SIZE
from tts_engine import get_tts_engine
from utils import convert_to_wav

v1_router = APIRouter(prefix="/v1", tags=["ElevenLabs Compatible v1"])
api_router = APIRouter(prefix="/api/tts", tags=["TTS Studio"])


class VoiceSettings(BaseModel):
    speed: float = Field(default=1.0, ge=0.5, le=2.0)


class TTSRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=5000)
    model_id: str = "kokoro-v1.0"
    voice_settings: Optional[VoiceSettings] = None
    speed: Optional[float] = Field(default=None, ge=0.5, le=2.0)
    lang: Optional[str] = None
    blend_voice_id: Optional[str] = None
    blend_ratio: float = Field(default=0.5, ge=0.0, le=1.0)


class StudioTTSRequest(TTSRequest):
    voice_id: str = "af_heart"


def _resolve_speed(req: TTSRequest) -> float:
    if req.speed is not None:
        return req.speed
    if req.voice_settings is not None:
        return req.voice_settings.speed
    return 1.0


async def _synthesize_wav_response(voice_id: str, req: TTSRequest) -> Response:
    engine = await asyncio.to_thread(get_tts_engine)
    speed = _resolve_speed(req)
    start_t = time.perf_counter()

    try:
        wav_bytes, sample_rate, duration = await asyncio.to_thread(
            engine.synthesize,
            req.text,
            voice_id,
            speed,
            req.lang,
            req.blend_voice_id,
            req.blend_ratio,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"TTS synthesis failed: {e}")

    gen_time = round(time.perf_counter() - start_t, 3)
    return Response(
        content=wav_bytes,
        media_type="audio/wav",
        headers={
            "Content-Disposition": f'inline; filename="{voice_id}.wav"',
            "X-Sample-Rate": str(sample_rate),
            "X-Audio-Duration": str(duration),
            "X-Generation-Time": str(gen_time),
        },
    )


@v1_router.get("/voices")
async def v1_list_voices():
    """ElevenLabs-compatible voice catalog endpoint."""
    engine = await asyncio.to_thread(get_tts_engine)
    voices = [
        {
            "voice_id": v["voice_id"],
            "name": v["name"],
            "category": "premade",
            "labels": {
                "accent": v["accent"],
                "gender": v["gender"],
                "language": v["lang"],
            },
        }
        for v in engine.list_voices()
    ]
    return {"voices": voices}


@v1_router.post("/text-to-speech/{voice_id}")
async def v1_text_to_speech(voice_id: str, req: TTSRequest):
    """ElevenLabs-compatible synchronous TTS endpoint returning WAV audio."""
    return await _synthesize_wav_response(voice_id, req)


@v1_router.post("/text-to-speech/{voice_id}/stream")
async def v1_text_to_speech_stream(voice_id: str, req: TTSRequest):
    """ElevenLabs-compatible streaming endpoint yielding raw 24kHz PCM16 chunks."""
    engine = await asyncio.to_thread(get_tts_engine)
    speed = _resolve_speed(req)

    # Validate before returning StreamingResponse so bad voice IDs return HTTP 400.
    if not engine.has_voice(voice_id):
        raise HTTPException(status_code=400, detail=f"Unknown voice_id '{voice_id}'.")
    if req.blend_voice_id and not engine.has_voice(req.blend_voice_id):
        raise HTTPException(status_code=400, detail=f"Unknown blend_voice_id '{req.blend_voice_id}'.")

    return StreamingResponse(
        engine.synthesize_stream_pcm(
            text=req.text,
            voice_id=voice_id,
            speed=speed,
            lang=req.lang,
            blend_voice_id=req.blend_voice_id,
            blend_ratio=req.blend_ratio,
        ),
        media_type="audio/pcm",
        headers={
            "X-Sample-Rate": "24000",
            "X-Channels": "1",
            "X-Bit-Depth": "16",
        },
    )


@v1_router.get("/models")
async def v1_list_models():
    """List local models available for TTS, STT, Speaker ID, and Emotion."""
    return {
        "models": [
            {
                "model_id": "kokoro-v1.0",
                "name": "Kokoro-82M ONNX",
                "can_do_text_to_speech": True,
                "can_do_voice_conversion": False,
                "description": "Fast CPU-friendly open-weights TTS with voice blending.",
            },
            {
                "model_id": f"faster-whisper-{WHISPER_MODEL_SIZE}",
                "name": f"Faster-Whisper ({WHISPER_MODEL_SIZE}, int8 CPU)",
                "can_do_text_to_speech": False,
                "can_do_speech_to_text": True,
                "description": "Local CTranslate2 int8 speech-to-text with Silero VAD.",
            },
        ]
    }


@v1_router.post("/speech-to-text")
async def v1_speech_to_text(
    file: UploadFile = File(...),
    model_id: str = Form("faster-whisper"),
):
    """ElevenLabs Scribe-compatible local Speech-to-Text endpoint."""
    from transcription_engine import get_transcription_engine

    safe_name = re.sub(r"[^A-Za-z0-9_.-]", "_", file.filename or "audio.wav")
    uid = uuid.uuid4().hex[:8]
    temp_path = os.path.join(UPLOAD_DIR, f"v1_stt_{uid}_{safe_name}")
    wav_path = f"{temp_path}.wav"

    try:
        content = await file.read()
        with open(temp_path, "wb") as f:
            f.write(content)

        await asyncio.to_thread(convert_to_wav, temp_path, wav_path)
        engine = await asyncio.to_thread(get_transcription_engine)
        segments = await asyncio.to_thread(engine.transcribe, wav_path)
        full_text = " ".join(seg["text"] for seg in segments).strip()

        return {
            "model_id": model_id,
            "backend": engine.backend,
            "text": full_text,
            "segments": segments,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Speech-to-text failed: {e}")
    finally:
        if os.path.exists(temp_path):
            os.remove(temp_path)
        if os.path.exists(wav_path):
            os.remove(wav_path)


@api_router.get("/voices")
async def api_list_voices():
    engine = await asyncio.to_thread(get_tts_engine)
    return {"voices": engine.list_voices()}


@api_router.post("/synthesize")
async def api_synthesize(req: StudioTTSRequest):
    return await _synthesize_wav_response(req.voice_id, req)
