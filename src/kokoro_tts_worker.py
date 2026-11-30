import argparse
from pathlib import Path

import soundfile as sf
import torch
from phonemizer import phonemize
from kokoro import KPipeline


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--text", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    text = args.text.strip()
    if not text:
        raise ValueError("Text must not be empty.")

    # Use eSpeak for phonemization because the English spaCy
    # pipeline failed in this environment.
    phonemes = phonemize(
        text,
        language="en-us",
        backend="espeak",
        strip=True,
        preserve_punctuation=True,
        with_stress=True,
    )

    if not phonemes.strip():
        raise RuntimeError("English phonemization returned empty output.")

    # This route successfully loads the model without the broken
    # English spaCy G2P initialization.
    pipeline = KPipeline(lang_code="e", device="cpu")
    voice_pack = pipeline.load_voice("af_heart").to(
        pipeline.model.device
    )

    with torch.inference_mode():
        result = KPipeline.infer(
            pipeline.model,
            phonemes,
            voice_pack,
            speed=1.0,
        )

    if result.audio is None:
        raise RuntimeError("Kokoro returned no audio.")

    output_path = Path(args.output).resolve()
    output_path.parent.mkdir(parents=True, exist_ok=True)

    sf.write(
        str(output_path),
        result.audio.cpu().numpy(),
        24000,
    )

    print(f"Generated: {output_path}")


if __name__ == "__main__":
    main()
