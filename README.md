# VoiceAttend — Local Open-Source Voice AI Suite

A **100% local, zero-cloud-cost Voice AI platform** combining **Text-to-Speech (Kokoro-82M ONNX)**, **Speech-to-Text (Faster-Whisper int8)**, **Speaker Verification (SpeechBrain ECAPA-TDNN)**, **Emotion Recognition (wav2vec2)**, and **Anti-Spoofing Liveness Challenges** — wrapped in a FastAPI backend with **ElevenLabs-compatible `/v1` endpoints**, a React web studio, and a Flutter Android app.

Runs out of the box on a **standard CPU** (no GPU server or paid API keys required).

---

## Features

| Capability | Engine | What it does |
|---|---|---|
| **TTS Studio & Streaming** | Kokoro-82M (`kokoro-onnx`) | 54 built-in voices, live PCM16 streaming, speed control, and **voice blending** (mix two speaker style vectors) |
| **ElevenLabs-Compatible API** | FastAPI `/v1/*` | Drop-in `/v1/voices`, `/v1/models`, `/v1/text-to-speech/{voice_id}`, `/stream`, and `/v1/speech-to-text` |
| **Speech-to-Text** | `faster-whisper` (`int8` + Silero VAD) | Fast CPU transcription with timestamps and silence filtering (`openai-whisper` fallback included) |
| **Speaker Recognition** | SpeechBrain `ECAPA-TDNN` | Enroll voiceprints and identify speakers across clips or meetings |
| **Emotion Detection** | SpeechBrain `wav2vec2` (IEMOCAP) | Detect `happy`, `sad`, `angry`, and `neutral` mood per speech segment |
| **Anti-Spoofing Attendance** | Whisper + ECAPA-TDNN Challenge | Generates single-use 90s random sentences to verify both live speech and speaker identity |
| **Web & Android Clients** | React 18 (Vite) + Flutter | Full web studio (`frontend/`) plus Android APK (`mobile/`) |

---

## Architecture

```mermaid
flowchart LR
    UI["React Studio + Flutter App + /v1 API Clients"] --> API["FastAPI Server (Port 8000)"]
    API --> TTS["Kokoro-82M ONNX (54 Voices, Blending, PCM Stream)"]
    API --> STT["Faster-Whisper int8 + Silero VAD"]
    API --> SPK["SpeechBrain ECAPA-TDNN (Speaker Voiceprints)"]
    API --> EMO["SpeechBrain wav2vec2 (Mood Detection)"]
    SPK --> DB[("SQLite Database")]
```

---

## Quickstart

### Option A: One-Command Docker

```bash
docker compose up --build
```

- **Web Studio:** http://localhost:5173
- **TTS Studio:** http://localhost:5173/tts
- **API Docs (Swagger):** http://localhost:8000/docs

Models and the SQLite database persist in Docker named volumes (`voice_models`, `voice_hf_cache`, `voice_db`).

### Option B: Local Development (Python + Node)

**1. Backend**

```bash
cd backend
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

> First run automatically downloads the local model checkpoints (`kokoro-v1.0.onnx` + `voices-v1.0.bin`, Faster-Whisper, ECAPA-TDNN, and wav2vec2) into `backend/pretrained_models/` and Hugging Face cache.

**2. Frontend**

```bash
cd frontend
npm install
npm run dev
```

Open **http://localhost:5173** in your browser.

---

## ElevenLabs-Compatible `/v1` API Examples

Point your scripts at `http://localhost:8000`:

```bash
# List available voices
curl http://localhost:8000/v1/voices

# Generate WAV speech
curl -X POST http://localhost:8000/v1/text-to-speech/af_heart \
  -H "Content-Type: application/json" \
  -d '{"text": "Hello from local Kokoro!", "voice_settings": {"speed": 1.0}}' \
  --output hello.wav

# Stream raw 24kHz 16-bit mono PCM chunks (with optional voice blending)
curl -X POST http://localhost:8000/v1/text-to-speech/af_heart/stream \
  -H "Content-Type: application/json" \
  -d '{"text": "Streaming audio locally.", "blend_voice_id": "bm_george", "blend_ratio": 0.5}' \
  --output stream.pcm

# Speech-to-Text
curl -X POST http://localhost:8000/v1/speech-to-text \
  -F "file=@hello.wav"
```

Ready-to-run Python examples are in [examples/](examples/):
- [tts_quickstart.py](examples/tts_quickstart.py)
- [stream_tts.py](examples/stream_tts.py)
- [stt_quickstart.py](examples/stt_quickstart.py)

---

## API Reference

### Voice AI (`/v1/*` & `/api/tts/*`)

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/v1/voices` | ElevenLabs-compatible voice list (54 voices) |
| `GET` | `/v1/models` | List active local TTS & STT models |
| `POST` | `/v1/text-to-speech/{voice_id}` | Synthesize WAV audio (`voice_settings.speed`, `blend_voice_id`, `blend_ratio`) |
| `POST` | `/v1/text-to-speech/{voice_id}/stream` | Stream raw `24kHz` `PCM16` chunks |
| `POST` | `/v1/speech-to-text` | Transcribe uploaded audio via Faster-Whisper |
| `GET` | `/api/tts/voices` | Voice catalog for the React TTS Studio |
| `POST` | `/api/tts/synthesize` | Synthesize WAV with duration & generation-time headers |

### Speaker ID, Emotion & Attendance (`/api/*`)

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/enroll/` | Enroll a speaker voiceprint (`name` + audio) |
| `GET` | `/api/enroll/speakers` | List enrolled speakers |
| `DELETE` | `/api/enroll/speakers/{id}` | Remove an enrolled speaker |
| `POST` | `/api/identify/` | Identify speaker from audio and log attendance |
| `POST` | `/api/session/process` | Full pipeline: transcribe + diarize + emotion per segment |
| `POST` | `/api/session/quick-mood` | Detect emotion (`happy`, `sad`, `angry`, `neutral`) from a clip |
| `GET` | `/api/attendance/` | Query attendance records (`event_name`, `date` filters) |
| `GET` | `/api/attendance/summary` | Attendance counts grouped by event |
| `GET` | `/api/challenge/new` | Generate a single-use random verification sentence (90s TTL) |
| `POST` | `/api/challenge/verify` | Verify spoken sentence + voiceprint, then mark attendance |

---

## Environment Variables

See [.env.example](.env.example):

| Variable | Default | Description |
|---|---|---|
| `WHISPER_MODEL_SIZE` | `base` | Whisper size (`tiny`, `base`, `small`, `medium`, `large-v3-turbo`) |
| `PRELOAD_SPEECHBRAIN` | `true` | Set `false` to skip background loading of ECAPA-TDNN & wav2vec2 until needed |
| `DISABLE_MODEL_PRELOAD` | `false` | Set `true` for instant API boot / lightweight testing |
| `DATABASE_URL` | `sqlite:///./voice_attendance.db` | SQLAlchemy database URL |

---

## Android App (`mobile/`)

The Flutter app provides three tabs (**Register**, **Attendance** with liveness challenge, and **Meeting** live chunked diarization + mood):

```bash
cd backend
uvicorn main:app --host 0.0.0.0 --port 8000

cd ../mobile
flutter build apk --release
```

Install `mobile/build/app/outputs/flutter-apk/app-release.apk`, open **Settings** in the app, and point it to `http://<your-PC-LAN-IP>:8000`.

---

## Testing & CI

```bash
cd backend
pytest -v
```

GitHub Actions ([.github/workflows/ci.yml](.github/workflows/ci.yml)) automatically validates Python bytecode compilation, backend `pytest` unit tests, and the Vite React production build on every push and pull request.

---

## Roadmap

- [ ] Consent-gated zero-shot voice cloning adapter (optional GPU plugin for Chatterbox / F5-TTS behind `/v1/voices/add`)
- [ ] Real-time WebSocket TTS input streaming (`/v1/text-to-speech/{voice_id}/stream-input`)
- [ ] `pgvector` speaker embedding search for large multi-tenant deployments
- [ ] Noise reduction / audio isolation preprocessing (DeepFilterNet)

---

## License

Released under the [MIT License](LICENSE). Model weights used by Kokoro-82M, Faster-Whisper, and SpeechBrain remain subject to their respective upstream open-source licenses.
