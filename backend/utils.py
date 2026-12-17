import os
import subprocess

def convert_to_wav(input_path: str, output_path: str):
    """Convert audio to 16kHz mono WAV using ffmpeg."""
    try:
        import imageio_ffmpeg
        ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        # Fallback if somehow not installed, though it should be
        ffmpeg_exe = "ffmpeg"
        
    # We use -y to overwrite, -ac 1 for mono, -ar 16000 for 16kHz sample rate
    subprocess.run([
        ffmpeg_exe, "-y", "-i", input_path, 
        "-ac", "1", "-ar", "16000", output_path
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
