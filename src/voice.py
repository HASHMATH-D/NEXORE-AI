from pathlib import Path
import os
import subprocess
import sys

from faster_whisper import WhisperModel

# NEXORE_AV_COMPAT_PATCH
import av

if not getattr(av.open, "_nexore_compat", False):
    _original_av_open = av.open

    def _nexore_av_open(*args, **kwargs):
        kwargs.pop("metadata_errors", None)
        return _original_av_open(*args, **kwargs)

    _nexore_av_open._nexore_compat = True
    av.open = _nexore_av_open

ROOT = Path(__file__).resolve().parents[1]
MODEL_DIR = ROOT / "models" / "whisper-small"
AUDIO_DIR = ROOT / "outputs" / "audio"

# Separate environment containing the verified Kokoro installation.
KOKORO_PYTHON = ROOT / ".venv-kokoro312" / "bin" / "python"
KOKORO_WORKER = ROOT / "src" / "kokoro_tts_worker.py"

_whisper = None


def transcribe_audio(audio_path, language_code="en-IN"):
    """Transcribe audio locally using the existing Faster-Whisper model."""
    global _whisper

    if _whisper is None:
        MODEL_DIR.parent.mkdir(parents=True, exist_ok=True)
        _whisper = WhisperModel(
            "small",
            device="cpu",
            compute_type="int8",
            download_root=str(ROOT / "models" / "whisper"),
        )

    language = language_code.split("-")[0] if language_code else None

    segments, info = _whisper.transcribe(
        str(audio_path),
        language=language,
        vad_filter=True,
    )

    transcript = " ".join(
        segment.text.strip() for segment in segments
    ).strip()

    return transcript, {
        "language": info.language,
        "language_probability": info.language_probability,
        "provider": "local-whisper",
    }


def synthesize_speech(
    text,
    output_path,
    language_code="en-IN",
    voice=None,
):
    """Generate a WAV reply using Kokoro's natural English voice."""
    text = str(text).strip()
    if not text:
        raise ValueError("Cannot synthesize empty text.")

    if not KOKORO_PYTHON.is_file():
        raise RuntimeError(
            f"Kokoro Python environment not found: {KOKORO_PYTHON}"
        )

    if not KOKORO_WORKER.is_file():
        raise RuntimeError(
            f"Kokoro worker not found: {KOKORO_WORKER}"
        )

    output_path = Path(output_path)
    if not output_path.is_absolute():
        output_path = ROOT / output_path

    output_path.parent.mkdir(parents=True, exist_ok=True)

    env = os.environ.copy()
    env.setdefault("HF_HOME", str(ROOT / "models" / "huggingface"))

    result = subprocess.run(
        [
            str(KOKORO_PYTHON),
            str(KOKORO_WORKER),
            "--text",
            text,
            "--output",
            str(output_path),
        ],
        cwd=str(ROOT),
        env=env,
        capture_output=True,
        text=True,
        timeout=180,
    )

    if result.returncode != 0:
        raise RuntimeError(
            "Kokoro speech generation failed.\n"
            + result.stderr[-4000:]
        )

    if not output_path.is_file() or output_path.stat().st_size == 0:
        raise RuntimeError("Kokoro did not create the requested WAV file.")

    return output_path
