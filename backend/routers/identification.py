from fastapi import APIRouter, UploadFile, File, Form, HTTPException
import os
import shutil
import numpy as np

from database import get_database, speakers, attendance_records
from config import UPLOAD_DIR
from speaker_engine import get_engine

router = APIRouter(prefix="/api/identify")

@router.post("/")
async def identify_speaker(
    audio: UploadFile = File(...),
    event_name: str = Form("General")
):
    db = get_database()
    engine = get_engine()
    
    temp_path = os.path.join(UPLOAD_DIR, f"temp_identify_{audio.filename}")
    wav_path = os.path.join(UPLOAD_DIR, f"temp_identify_{audio.filename}.wav")
    try:
        with open(temp_path, "wb") as f:
            shutil.copyfileobj(audio.file, f)
            
        from utils import convert_to_wav
        convert_to_wav(temp_path, wav_path)
            
        query = speakers.select()
        rows = await db.fetch_all(query)
        
        enrolled_speakers = []
        for row in rows:
            emb_array = np.frombuffer(row.embedding, dtype=np.float32)
            enrolled_speakers.append({
                "id": row.id,
                "name": row.name,
                "embedding": emb_array
            })
            
        best_match_name, confidence = engine.identify_speaker(wav_path, enrolled_speakers)
        
        if best_match_name:
            speaker_id = next(s["id"] for s in enrolled_speakers if s["name"] == best_match_name)
            
            insert_query = attendance_records.insert().values(
                speaker_id=speaker_id,
                event_name=event_name,
                confidence=confidence
            )
            await db.execute(insert_query)
            
            return {
                "identified": True,
                "speaker": best_match_name,
                "confidence": float(confidence),
                "attendance_marked": True
            }
        else:
            return {
                "identified": False,
                "speaker": None,
                "confidence": 0.0,
                "attendance_marked": False
            }
            
    finally:
        if os.path.exists(temp_path):
            os.remove(temp_path)
        if os.path.exists(wav_path):
            os.remove(wav_path)
