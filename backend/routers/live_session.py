from fastapi import APIRouter, UploadFile, File, Form, HTTPException
import os
import shutil
import numpy as np
import tempfile
import soundfile as sf

from database import get_database, speakers
from config import UPLOAD_DIR, SAMPLE_RATE
from speaker_engine import get_engine
from transcription_engine import get_transcription_engine
from emotion_engine import get_emotion_engine

from utils import convert_to_wav

router = APIRouter(prefix="/api/session")

@router.post("/process")
async def process_session(
    audio: UploadFile = File(...),
    event_name: str = Form("General Session")
):
    """
    Process a full audio recording:
    1. Transcribe with timestamps
    2. Identify speaker per segment
    3. Detect emotion per segment
    Returns rich diarized transcript.
    """
    db = get_database()
    speaker_engine = get_engine()
    transcription_engine = get_transcription_engine()
    emotion_engine = get_emotion_engine()
    
    temp_path = os.path.join(UPLOAD_DIR, f"session_{audio.filename}")
    wav_path = os.path.join(UPLOAD_DIR, f"session_{audio.filename}.wav")
    
    try:
        with open(temp_path, "wb") as f:
            shutil.copyfileobj(audio.file, f)
            
        # Convert webm/mp4 to 16kHz mono WAV using ffmpeg
        convert_to_wav(temp_path, wav_path)
            
        segments = transcription_engine.transcribe(wav_path)
        
        if not segments:
            # Measure actual duration of audio
            import soundfile as sf
            info = sf.info(wav_path)
            duration = round(float(info.duration), 2)
            return {
                "transcript": [],
                "summary": {
                    "total_segments": 0,
                    "speakers_detected": [],
                    "num_speakers": 0,
                    "emotion_distribution": {"neutral": 0},
                    "overall_mood": "neutral",
                    "overall_mood_emoji": "😐",
                    "duration": duration,
                    "event_name": event_name,
                    "message": "No speech detected in this recording."
                }
            }
            
        import soundfile as sf
        import torch
        import torchaudio
        data, fs = sf.read(wav_path, dtype="float32")
        signal = torch.from_numpy(data).unsqueeze(0) if data.ndim == 1 else torch.from_numpy(data.T)
        if fs != SAMPLE_RATE:
            resampler = torchaudio.transforms.Resample(orig_freq=fs, new_freq=SAMPLE_RATE)
            signal = resampler(signal)
            fs = SAMPLE_RATE
            
        if signal.shape[0] > 1:
            signal = signal.mean(dim=0, keepdim=True)
            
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
            
        transcript = []
        for seg in segments:
            start_sample = int(seg["start"] * fs)
            end_sample = int(seg["end"] * fs)
            
            end_sample = min(end_sample, signal.shape[1])
            if start_sample >= end_sample:
                continue
            
            segment_audio = signal[:, start_sample:end_sample]
            
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
                tmp_path = tmp.name
                sf.write(tmp_path, segment_audio.squeeze().cpu().numpy(), fs)
            
            try:
                speaker_name = "Unknown"
                speaker_confidence = 0.0
                
                if enrolled_speakers:
                    duration = seg["end"] - seg["start"]
                    if duration >= 0.5:
                        try:
                            name, conf = speaker_engine.identify_speaker(tmp_path, enrolled_speakers)
                            if name:
                                speaker_name = name
                                speaker_confidence = float(conf)
                        except Exception as e:
                            print(f"Speaker ID error for segment: {e}")
                            
                emotion = "neutral"
                emotion_scores = {}
                try:
                    emotion, emotion_scores = emotion_engine.detect_emotion(tmp_path)
                except Exception as e:
                    print(f"Emotion detection error for segment: {e}")
                    emotion_scores = {"neutral": 1.0}
                
                transcript.append({
                    "start": seg["start"],
                    "end": seg["end"],
                    "text": seg["text"],
                    "speaker": speaker_name,
                    "speaker_confidence": round(speaker_confidence, 3),
                    "emotion": emotion,
                    "emotion_emoji": emotion_engine.EMOJI_MAP.get(emotion, "😐"),
                    "emotion_scores": emotion_scores
                })
            finally:
                if os.path.exists(tmp_path):
                    os.remove(tmp_path)
                    
        speakers_found = list(set(t["speaker"] for t in transcript))
        emotion_counts = {}
        for t in transcript:
            e = t["emotion"]
            emotion_counts[e] = emotion_counts.get(e, 0) + 1
            
        if emotion_counts:
            overall_mood = max(emotion_counts, key=emotion_counts.get)
        else:
            overall_mood = "neutral"
        
        summary = {
            "total_segments": len(transcript),
            "speakers_detected": speakers_found,
            "num_speakers": len(speakers_found),
            "emotion_distribution": emotion_counts,
            "overall_mood": overall_mood,
            "overall_mood_emoji": emotion_engine.EMOJI_MAP.get(overall_mood, "😐"),
            "duration": round(max(t["end"] for t in transcript) if transcript else 0, 2),
            "event_name": event_name
        }
        
        return {
            "transcript": transcript,
            "summary": summary
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Processing failed: {str(e)}")
    finally:
        if os.path.exists(temp_path):
            os.remove(temp_path)
        if 'wav_path' in locals() and os.path.exists(wav_path):
            os.remove(wav_path)

@router.post("/quick-mood")
async def quick_mood(
    audio: UploadFile = File(...)
):
    """
    Quick endpoint: just detect mood from a short audio clip.
    No transcription or speaker ID — just emotion.
    """
    emotion_engine = get_emotion_engine()
    temp_path = os.path.join(UPLOAD_DIR, f"mood_{audio.filename}")
    wav_path = os.path.join(UPLOAD_DIR, f"mood_{audio.filename}.wav")
    
    try:
        with open(temp_path, "wb") as f:
            shutil.copyfileobj(audio.file, f)
            
        convert_to_wav(temp_path, wav_path)
        
        emotion, scores = emotion_engine.detect_emotion(wav_path)
        
        return {
            "emotion": emotion,
            "emoji": emotion_engine.EMOJI_MAP.get(emotion, "😐"),
            "scores": scores
        }
    finally:
        if os.path.exists(temp_path):
            os.remove(temp_path)
        if os.path.exists(wav_path):
            os.remove(wav_path)
