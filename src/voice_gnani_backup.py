import os
from pathlib import Path
from dotenv import load_dotenv
from gnani.stt import GnaniSTTClient
from gnani.tts import GnaniTTSClient

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")

def get_clients():
    key = os.getenv("GNANI_API_KEY", "").strip()
    if not key:
        raise RuntimeError("GNANI_API_KEY is missing. Configure it in /mnt/d/VoiceOps2026/.env")
    return GnaniSTTClient(api_key=key), GnaniTTSClient(api_key=key)

def transcribe_audio(audio_path, language_code="en-IN"):
    stt, _ = get_clients()
    result = stt.transcribe(str(audio_path), language_code=language_code)
    return result.get("transcript", ""), result

def synthesize_speech(text, output_path, language_code="en-IN", voice="Kaveri"):
    _, tts = get_clients()
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    tts.synthesize(
        text,
        voice=voice,
        model="timbre-v2.5",
        language=language_code,
        output_file=str(output_path),
    )
    if not output_path.exists():
        raise RuntimeError("Gnani did not create the expected audio output file.")
    return output_path
