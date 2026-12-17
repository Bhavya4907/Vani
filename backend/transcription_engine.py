"""
Speech-to-Text engine using faster-whisper (CTranslate2 int8 on CPU) with
automatic fallback to openai-whisper if needed.
"""

from math import gcd
import numpy as np
import soundfile as sf
from scipy.signal import resample_poly

from config import SAMPLE_RATE, WHISPER_MODEL_SIZE


def _load_audio_16k_mono(audio_path: str) -> np.ndarray:
    """
    Decode WAV audio into a 16kHz mono float32 waveform without PyAV's av.open
    (av>=19 removed the metadata_errors kwarg used by faster_whisper.decode_audio).
    """
    data, fs = sf.read(audio_path, dtype="float32")
    if data.ndim > 1:
        data = data.mean(axis=1)
    if fs != SAMPLE_RATE and len(data) > 0:
        factor = gcd(int(fs), SAMPLE_RATE)
        data = resample_poly(data, SAMPLE_RATE // factor, int(fs) // factor)
    return np.ascontiguousarray(data, dtype=np.float32)


class TranscriptionEngine:
    def __init__(self, model_size: str = WHISPER_MODEL_SIZE):
        """Load faster-whisper with int8 quantization for fast CPU inference."""
        self.backend = None
        self.model = None

        try:
            from faster_whisper import WhisperModel

            self.model = WhisperModel(
                model_size,
                device="cpu",
                compute_type="int8",
            )
            self.backend = "faster-whisper"
            print(f"TranscriptionEngine: faster-whisper ({model_size}, int8 CPU) loaded.")
        except Exception as e:
            print(f"faster-whisper load failed ({e}); falling back to openai-whisper.")
            import whisper

            self.model = whisper.load_model(model_size)
            self.backend = "openai-whisper"
            print(f"TranscriptionEngine: openai-whisper ({model_size}) loaded.")

    def transcribe(self, audio_path: str) -> list[dict]:
        """
        Transcribe audio and return segments with timestamps.
        Returns: [{"start": float, "end": float, "text": str}, ...]
        """
        if self.backend == "faster-whisper":
            waveform = _load_audio_16k_mono(audio_path)
            if waveform.size == 0:
                return []

            try:
                segments_iter, _info = self.model.transcribe(
                    waveform,
                    vad_filter=True,
                    vad_parameters={"min_silence_duration_ms": 300},
                )
                segments_out = []
                for segment in segments_iter:
                    text = (segment.text or "").strip()
                    if text:
                        segments_out.append({
                            "start": round(float(segment.start), 2),
                            "end": round(float(segment.end), 2),
                            "text": text,
                        })
                return segments_out
            except ValueError:
                # Silero VAD can raise ValueError if an audio clip contains zero speech frames.
                return []

        # Fallback: openai-whisper
        result = self.model.transcribe(audio_path, fp16=False)
        segments_out = []
        for segment in result.get("segments", []):
            text = segment.get("text", "").strip()
            if text:
                segments_out.append({
                    "start": round(segment.get("start", 0.0), 2),
                    "end": round(segment.get("end", 0.0), 2),
                    "text": text,
                })

        if not segments_out and result.get("text", "").strip():
            segments_out.append({
                "start": 0.0,
                "end": 3.0,
                "text": result.get("text", "").strip(),
            })

        return segments_out


_transcription_instance = None


def get_transcription_engine() -> TranscriptionEngine:
    global _transcription_instance
    if _transcription_instance is None:
        _transcription_instance = TranscriptionEngine()
    return _transcription_instance
