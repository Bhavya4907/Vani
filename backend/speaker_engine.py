import numpy as np
from scipy.spatial.distance import cosine
from typing import Tuple, Optional, List, Dict, Any

from config import SIMILARITY_THRESHOLD, SAMPLE_RATE
from patch_speechbrain import apply_speechbrain_patches


class SpeakerEngine:
    def __init__(self):
        apply_speechbrain_patches()
        self.model = None
        EncoderClassifier = None
        try:
            from speechbrain.inference.speaker import EncoderClassifier
        except Exception:
            try:
                from speechbrain.pretrained import EncoderClassifier
            except Exception:
                EncoderClassifier = None

        if EncoderClassifier is None:
            print("SpeechBrain EncoderClassifier could not be imported.")
            return

        try:
            self.model = EncoderClassifier.from_hparams(
                source="speechbrain/spkrec-ecapa-voxceleb",
                savedir="pretrained_models/spkrec-ecapa-voxceleb",
            )
            print("SpeakerEngine: ECAPA-TDNN model loaded successfully.")
        except Exception as e:
            print(f"Error loading speaker model: {e}")

    def extract_embedding(self, audio_path: str) -> np.ndarray:
        if not self.model:
            raise RuntimeError("Speaker model not loaded. Check server logs during startup.")

        import soundfile as sf
        import torch
        import torchaudio

        data, fs = sf.read(audio_path, dtype="float32")
        if data.ndim == 1:
            signal = torch.from_numpy(data).unsqueeze(0)
        else:
            signal = torch.from_numpy(data.T)

        if fs != SAMPLE_RATE:
            resampler = torchaudio.transforms.Resample(orig_freq=fs, new_freq=SAMPLE_RATE)
            signal = resampler(signal)

        embeddings = self.model.encode_batch(signal)
        return embeddings.squeeze().cpu().numpy()

    def compare_embeddings(self, emb1: np.ndarray, emb2: np.ndarray) -> float:
        return float(1.0 - cosine(emb1, emb2))

    def identify_speaker(
        self, audio_path: str, enrolled_speakers: List[Dict[str, Any]]
    ) -> Tuple[Optional[str], float]:
        emb1 = self.extract_embedding(audio_path)

        best_match_name = None
        best_confidence = 0.0

        for speaker in enrolled_speakers:
            emb2 = speaker["embedding"]
            similarity = self.compare_embeddings(emb1, emb2)
            if similarity > best_confidence:
                best_confidence = similarity
                best_match_name = speaker["name"]

        if best_confidence >= SIMILARITY_THRESHOLD:
            return best_match_name, best_confidence
        return None, 0.0


_engine_instance = None


def get_engine() -> SpeakerEngine:
    global _engine_instance
    if _engine_instance is None:
        _engine_instance = SpeakerEngine()
    return _engine_instance
