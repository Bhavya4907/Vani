import numpy as np
from typing import Tuple

from patch_speechbrain import apply_speechbrain_patches


class EmotionEngine:
    EMOTIONS = ["neutral", "angry", "happy", "sad"]
    EMOJI_MAP = {
        "neutral": "😐",
        "angry": "😠",
        "happy": "😊",
        "sad": "😢",
    }

    def __init__(self):
        apply_speechbrain_patches()
        self.model = None
        foreign_class = None
        try:
            from speechbrain.inference.interfaces import foreign_class
        except Exception:
            try:
                from speechbrain.pretrained.interfaces import foreign_class
            except Exception:
                foreign_class = None

        if foreign_class is None:
            print("SpeechBrain foreign_class not available for emotion recognition.")
            return
        try:
            self.model = foreign_class(
                source="speechbrain/emotion-recognition-wav2vec2-IEMOCAP",
                pymodule_file="custom_interface.py",
                classname="CustomEncoderWav2vec2Classifier",
                savedir="pretrained_models/emotion-recognition",
            )
        except Exception as e:
            print(f"Error loading emotion model: {e}")
            self.model = None

    def detect_emotion(self, audio_path: str) -> Tuple[str, dict]:
        """
        Detect emotion from audio file.
        Returns: (predicted_emotion: str, scores: dict mapping emotion->probability)
        """
        if not self.model:
            return "neutral", {e: 0.25 for e in self.EMOTIONS}

        try:
            out_prob, score, index, text_lab = self.model.classify_file(audio_path)
            probs = out_prob.squeeze().cpu().numpy()
            scores = {}
            for i, emotion in enumerate(self.EMOTIONS):
                if i < len(probs):
                    scores[emotion] = round(float(probs[i]), 3)
                else:
                    scores[emotion] = 0.0

            predicted = text_lab[0] if text_lab else "neutral"
            predicted = predicted.lower()

            if predicted not in self.EMOTIONS:
                label_map = {"hap": "happy", "ang": "angry", "neu": "neutral", "sad": "sad"}
                predicted = label_map.get(predicted[:3], "neutral")

            return predicted, scores
        except Exception as e:
            print(f"Emotion detection error: {e}")
            return "neutral", {e_name: 0.25 for e_name in self.EMOTIONS}

    def detect_emotion_from_array(self, audio_array: np.ndarray, sample_rate: int = 16000) -> Tuple[str, dict]:
        """Detect emotion from numpy array by saving to temp file."""
        import tempfile
        import soundfile as sf

        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            sf.write(f.name, audio_array, sample_rate)
            return self.detect_emotion(f.name)


_emotion_instance = None


def get_emotion_engine() -> EmotionEngine:
    global _emotion_instance
    if _emotion_instance is None:
        _emotion_instance = EmotionEngine()
    return _emotion_instance
