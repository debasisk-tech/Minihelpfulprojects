"""Speech-to-text transcription using Groq Whisper (whisper-large-v3-turbo)."""
from __future__ import annotations

import io
import logging

from groq import Groq

from src.utils.config import get_groq_api_key, get_whisper_model

logger = logging.getLogger(__name__)


def transcribe_audio_bytes(
    audio_bytes: bytes,
    filename: str = "voice_command.wav",
    groq_client: Groq | None = None,
) -> str:
    """Transcribe raw audio bytes into plain text using Groq Whisper."""
    if not audio_bytes:
        raise ValueError("Audio payload is empty.")

    client = groq_client
    if client is None:
        key = get_groq_api_key()
        if not key:
            raise ValueError("GROQ_API_KEY is required for voice transcription.")
        client = Groq(api_key=key)

    buf = io.BytesIO(audio_bytes)
    buf.name = filename
    resp = client.audio.transcriptions.create(
        file=(filename, buf.read()),
        model=get_whisper_model(),
        response_format="text",
    )
    text = (resp if isinstance(resp, str) else getattr(resp, "text", str(resp))).strip()
    logger.info("Transcribed %d bytes -> %d chars", len(audio_bytes), len(text))
    return text
