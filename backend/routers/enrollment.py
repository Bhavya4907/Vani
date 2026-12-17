from fastapi import APIRouter, UploadFile, File, Form, HTTPException, Depends
import os
import shutil
import numpy as np

from database import get_database, speakers
from config import UPLOAD_DIR
from speaker_engine import get_engine

router = APIRouter(prefix="/api/enroll")

@router.post("/")
async def enroll_speaker(
    name: str = Form(...),
    audio: UploadFile = File(...)
):
    db = get_database()
    engine = get_engine()
    
    # Check if duplicate name
    query = speakers.select().where(speakers.c.name == name)
    existing = await db.fetch_one(query)
    if existing:
        raise HTTPException(status_code=400, detail="Speaker with this name already exists")
        
    temp_path = os.path.join(UPLOAD_DIR, f"temp_enroll_{audio.filename}")
    wav_path = os.path.join(UPLOAD_DIR, f"temp_enroll_{audio.filename}.wav")
    try:
        with open(temp_path, "wb") as f:
            shutil.copyfileobj(audio.file, f)
            
        # Convert webm/mp4 to 16kHz mono WAV using ffmpeg
        from utils import convert_to_wav
        convert_to_wav(temp_path, wav_path)
            
        embedding = engine.extract_embedding(wav_path)
        embedding_bytes = embedding.tobytes()
        
        from datetime import datetime
        insert_query = speakers.insert().values(
            name=name,
            embedding=embedding_bytes,
            created_at=datetime.utcnow()
        )
        speaker_id = await db.execute(insert_query)
        
        return {
            "message": "Speaker enrolled successfully",
            "speaker": {
                "id": speaker_id,
                "name": name
            }
        }
    finally:
        if os.path.exists(temp_path):
            os.remove(temp_path)
        if os.path.exists(wav_path):
            os.remove(wav_path)

@router.get("/speakers")
async def list_speakers():
    db = get_database()
    query = speakers.select()
    rows = await db.fetch_all(query)
    
    return {
        "speakers": [
            {
                "id": row.id,
                "name": row.name,
                "created_at": row.created_at
            }
            for row in rows
        ]
    }

@router.delete("/speakers/{speaker_id}")
async def remove_speaker(speaker_id: int):
    db = get_database()
    query = speakers.delete().where(speakers.c.id == speaker_id)
    await db.execute(query)
    return {"message": "Speaker removed successfully"}
