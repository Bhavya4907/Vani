# Contributing to VoiceAttend

Contributions are welcome — whether it's new voice engines, cleaner frontend UX, GPU/ONNX optimizations, or bug fixes.

## Local Development

1. **Backend:**
   ```bash
   cd backend
   pip install -r requirements.txt
   uvicorn main:app --reload --port 8000
   ```
2. **Frontend:**
   ```bash
   cd frontend
   npm install
   npm run dev
   ```
3. **Run Tests:**
   ```bash
   cd backend
   pytest -v
   ```

## Guidelines

- Keep CPU-first usability intact: heavy GPU models should live behind optional engine adapters so laptops without CUDA can still run the core suite.
- Avoid committing model weights (`pretrained_models/`, `wav2vec2_checkpoints/`), databases (`*.db`), or `node_modules/`.
- Add tests in `backend/tests/` for any new API route or audio helper.
