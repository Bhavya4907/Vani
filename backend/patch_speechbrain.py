"""
Patch compatibility issues between SpeechBrain 1.0.0, modern libraries, and Whisper:
1. ffmpeg (inject imageio_ffmpeg executable onto PATH as ffmpeg.exe)
2. torchaudio (removed list_audio_backends)
3. huggingface_hub (removed use_auth_token, raises RemoteEntryNotFoundError)
4. transformers (removed AutoModelWithLMHead)
"""
import os
import shutil

_ffmpeg_initialized = False
_speechbrain_patched = False


def ensure_ffmpeg_on_path() -> None:
    """Lightweight PATH setup for ffmpeg without importing heavy torch/torchaudio."""
    global _ffmpeg_initialized
    if _ffmpeg_initialized:
        return
    _ffmpeg_initialized = True
    try:
        import imageio_ffmpeg

        ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
        ffmpeg_dir = os.path.dirname(ffmpeg_exe)
        target_ffmpeg = os.path.join(ffmpeg_dir, "ffmpeg.exe")
        if not os.path.exists(target_ffmpeg):
            shutil.copyfile(ffmpeg_exe, target_ffmpeg)
        if ffmpeg_dir not in os.environ.get("PATH", ""):
            os.environ["PATH"] = ffmpeg_dir + os.pathsep + os.environ["PATH"]
    except Exception as e:
        print(f"Warning initializing ffmpeg on PATH: {e}")


def apply_speechbrain_patches() -> None:
    """Apply runtime shims needed by SpeechBrain 1.0.0 on first heavy-ML load."""
    global _speechbrain_patched
    ensure_ffmpeg_on_path()
    if _speechbrain_patched:
        return
    _speechbrain_patched = True

    try:
        import torchaudio

        if not hasattr(torchaudio, "list_audio_backends"):
            torchaudio.list_audio_backends = lambda: ["soundfile"]
    except ImportError:
        pass

    try:
        import transformers

        if not hasattr(transformers, "AutoModelWithLMHead"):
            transformers.AutoModelWithLMHead = getattr(transformers, "AutoModelForCausalLM", None)
    except ImportError:
        pass

    try:
        import huggingface_hub
        import huggingface_hub.errors as hf_err

        _orig_hf_hub_download = huggingface_hub.hf_hub_download

        def _patched_hf_hub_download(*args, **kwargs):
            if "use_auth_token" in kwargs:
                kwargs["token"] = kwargs.pop("use_auth_token")
            try:
                return _orig_hf_hub_download(*args, **kwargs)
            except (hf_err.RemoteEntryNotFoundError, hf_err.EntryNotFoundError) as e:
                raise ValueError(f"File not found on HF hub: {e}") from e

        huggingface_hub.hf_hub_download = _patched_hf_hub_download
    except ImportError:
        pass


ensure_ffmpeg_on_path()
