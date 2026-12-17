import asyncio
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

import patch_speechbrain  # noqa: F401 - Lightweight ffmpeg PATH setup
from database import init_db, get_database
from routers import enrollment, identification, attendance, live_session, challenge, tts


async def preload_models():
    if os.getenv("DISABLE_MODEL_PRELOAD", "").lower() in ("1", "true", "yes"):
        return
    loop = asyncio.get_running_loop()
    try:
        print("Preloading fast local TTS & STT engines in background...")
        from tts_engine import get_tts_engine
        await loop.run_in_executor(None, get_tts_engine)
        from transcription_engine import get_transcription_engine
        await loop.run_in_executor(None, get_transcription_engine)

        if os.getenv("PRELOAD_SPEECHBRAIN", "true").lower() in ("1", "true", "yes"):
            from speaker_engine import get_engine
            await loop.run_in_executor(None, get_engine)
            from emotion_engine import get_emotion_engine
            await loop.run_in_executor(None, get_emotion_engine)
        print("Background model preload complete!")
    except Exception as e:
        print(f"Warning: background engine preload error: {e}")

@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    db = get_database()
    await db.connect()
    # Preload models in background without blocking server startup
    asyncio.create_task(preload_models())
    yield
    await db.disconnect()

app = FastAPI(lifespan=lifespan, title="Voice Attendance System")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-Sample-Rate", "X-Audio-Duration", "X-Generation-Time"],
)

app.include_router(enrollment.router)
app.include_router(identification.router)
app.include_router(attendance.router)
app.include_router(live_session.router)
app.include_router(challenge.router)
app.include_router(tts.v1_router)
app.include_router(tts.api_router)

@app.get("/")
async def root():
    return {
        "status": "running",
        "service": "Voice Attendance & Local Voice AI Suite",
        "features": [
            "enrollment",
            "identification",
            "attendance",
            "live_session",
            "mood_detection",
            "text_to_speech",
            "elevenlabs_v1_compat",
        ],
    }

@app.get("/health")
async def health():
    return {"status": "ok"}
