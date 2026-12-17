"""
Challenge-response attendance.

The client first asks for a random sentence, then records the attendee
reading it. Attendance is marked only if:
  1. the challenge is fresh and unused (stops replaying an old upload),
  2. Whisper's transcript matches the sentence (stops pre-recorded clips),
  3. the voice matches the claimed speaker's voiceprint.
"""
from fastapi import APIRouter, UploadFile, File, Form, HTTPException
import os
import re
import shutil
import secrets
import time
import difflib
import numpy as np

from database import get_database, speakers, attendance_records
from config import UPLOAD_DIR, SIMILARITY_THRESHOLD
from speaker_engine import get_engine
from transcription_engine import get_transcription_engine
from utils import convert_to_wav

router = APIRouter(prefix="/api/challenge")

CHALLENGE_TTL_SECONDS = 90
TEXT_MATCH_THRESHOLD = 0.7

# Plain, easy-to-pronounce words. No numbers: Whisper may write "7" for "seven".
ADJECTIVES = [
    "purple", "quiet", "golden", "happy", "silver", "brave", "gentle", "bright",
    "tiny", "ancient", "frozen", "wooden", "sleepy", "clever", "orange", "rusty",
]
NOUNS = [
    "tiger", "river", "window", "garden", "rocket", "pencil", "mountain", "basket",
    "dragon", "lantern", "teacher", "bicycle", "island", "candle", "forest", "robot",
]
VERBS = [
    "jumps over", "walks past", "paints", "carries", "follows", "watches",
    "builds", "finds", "chases", "opens", "visits", "cleans",
]
PLACES = [
    "near the station", "before sunrise", "in the kitchen", "after lunch",
    "by the lake", "on the roof", "under the bridge", "during the storm",
]

# challenge_id -> {"sentence": str, "expires": float}
_challenges: dict[str, dict] = {}


def _random_sentence() -> str:
    pick = secrets.choice
    return (
        f"The {pick(ADJECTIVES)} {pick(NOUNS)} {pick(VERBS)} "
        f"the {pick(ADJECTIVES)} {pick(NOUNS)} {pick(PLACES)}"
    )


def _purge_expired():
    now = time.time()
    for cid in [c for c, v in _challenges.items() if v["expires"] < now]:
        del _challenges[cid]


def _normalize(text: str) -> list[str]:
    return re.sub(r"[^a-z\s]", " ", text.lower()).split()


def _text_similarity(expected: str, spoken: str) -> float:
    return difflib.SequenceMatcher(None, _normalize(expected), _normalize(spoken)).ratio()


@router.get("/new")
async def new_challenge():
    _purge_expired()
    challenge_id = secrets.token_urlsafe(16)
    sentence = _random_sentence()
    _challenges[challenge_id] = {
        "sentence": sentence,
        "expires": time.time() + CHALLENGE_TTL_SECONDS,
    }
    return {
        "challenge_id": challenge_id,
        "sentence": sentence,
        "expires_in": CHALLENGE_TTL_SECONDS,
    }


@router.post("/verify")
async def verify_challenge(
    challenge_id: str = Form(...),
    speaker_id: int = Form(...),
    event_name: str = Form("General"),
    audio: UploadFile = File(...),
):
    _purge_expired()
    # Single use: pop it so the same challenge can't be retried with another clip
    challenge = _challenges.pop(challenge_id, None)
    if not challenge:
        raise HTTPException(status_code=400, detail="Challenge expired or already used. Request a new sentence.")

    db = get_database()
    row = await db.fetch_one(speakers.select().where(speakers.c.id == speaker_id))
    if not row:
        raise HTTPException(status_code=404, detail="Speaker not found")

    safe_name = re.sub(r"[^A-Za-z0-9_.-]", "_", audio.filename or "clip")
    temp_path = os.path.join(UPLOAD_DIR, f"challenge_{challenge_id}_{safe_name}")
    wav_path = temp_path + ".wav"
    try:
        with open(temp_path, "wb") as f:
            shutil.copyfileobj(audio.file, f)
        convert_to_wav(temp_path, wav_path)

        # 1. Did they say the sentence?
        segments = get_transcription_engine().transcribe(wav_path)
        spoken = " ".join(s["text"] for s in segments).strip()
        text_score = _text_similarity(challenge["sentence"], spoken)
        text_ok = text_score >= TEXT_MATCH_THRESHOLD

        # 2. Is it their voice?
        engine = get_engine()
        claimed = np.frombuffer(row.embedding, dtype=np.float32)
        voice_score = engine.compare_embeddings(engine.extract_embedding(wav_path), claimed)
        voice_ok = voice_score >= SIMILARITY_THRESHOLD

        marked = text_ok and voice_ok
        if marked:
            await db.execute(attendance_records.insert().values(
                speaker_id=speaker_id,
                event_name=event_name,
                confidence=float(voice_score),
            ))

        if marked:
            message = f"Attendance marked for {row.name}"
        elif not text_ok and not voice_ok:
            message = "Sentence did not match and voice was not recognised"
        elif not text_ok:
            message = "You did not read the sentence shown on screen"
        else:
            message = f"Voice does not match {row.name}'s voiceprint"

        return {
            "attendance_marked": marked,
            "message": message,
            "speaker": row.name,
            "expected_sentence": challenge["sentence"],
            "heard_sentence": spoken,
            "text_match": round(text_score, 3),
            "text_ok": text_ok,
            "voice_match": round(float(voice_score), 3),
            "voice_ok": voice_ok,
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Verification failed: {e}")
    finally:
        for p in (temp_path, wav_path):
            if os.path.exists(p):
                os.remove(p)
