# VoiceOps 2026

## Project Overview

VoiceOps 2026 is a voice-enabled customer support agent designed to answer user questions using company documents and maintain a conversational interaction.

The project combines local speech recognition, a retrieval-based support agent, and text-to-speech generation.

## Main Features

- Voice input through a Streamlit interface.
- Speech-to-text transcription using Faster-Whisper.
- Document-based question answering.
- Text-to-speech generation using Kokoro.
- Local inference for the configured speech models.

## Project Structure

- `app.py` — Streamlit application.
- `src/` — Application logic, agent, retrieval, and voice integration.
- `scripts/` — Supporting scripts.
- `dataset/` — Project datasets.
- `outputs/` — Generated project outputs.
- `requirements.txt` — Python package versions for the main environment.
- `.env.example` — Example environment configuration.

## Setup

1. Install Python 3.12.
2. Create and activate a virtual environment for the main application.
3. Install the main dependencies:

   `pip install -r requirements.txt`

4. Configure the separate Kokoro environment as required by `src/voice.py`.
5. Download or configure the required Whisper, embedding, and Kokoro model files.
6. Review `.env.example` and configure any required environment variables.

## Run

Start the application from the project root:

`streamlit run app.py`

## Notes

Model files and virtual environments are not included in the submission archive. Follow the setup steps and configure the required models before running the application.
