import os

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./voice_attendance.db")
UPLOAD_DIR = os.getenv("UPLOAD_DIR", "./uploads")
SIMILARITY_THRESHOLD = 0.25
MIN_ENROLLMENT_DURATION = 2.0
SAMPLE_RATE = 16000

WHISPER_MODEL_SIZE = os.getenv("WHISPER_MODEL_SIZE", "base")

KOKORO_DIR = os.path.join(os.path.dirname(__file__), "pretrained_models", "kokoro")
KOKORO_MODEL_PATH = os.path.join(KOKORO_DIR, "kokoro-v1.0.onnx")
KOKORO_VOICES_PATH = os.path.join(KOKORO_DIR, "voices-v1.0.bin")
KOKORO_MODEL_URL = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx"
KOKORO_VOICES_URL = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin"

if not os.path.exists(UPLOAD_DIR):
    os.makedirs(UPLOAD_DIR)
