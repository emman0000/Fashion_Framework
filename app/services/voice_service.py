"""Groq transcription plus free local Kokoro persona speech for Stockline."""

from __future__ import annotations

import base64
import io
import os
import re
from threading import Lock
from typing import Any
import wave

import httpx
import numpy as np

from app.config import (
    GROQ_API_BASE_URL,
    KOKORO_CACHE_DIR,
    MODEL_TIMEOUT_SECONDS,
    groq_api_keys,
)


class VoiceServiceError(RuntimeError):
    """A user-safe error from Groq speech services."""


FAILOVER_STATUSES = {401, 403, 429, 500, 502, 503, 504}
TRANSCRIPTION_MODEL = "whisper-large-v3-turbo"
KOKORO_ESPEAK_EXECUTABLE = r"C:\Program Files\eSpeak NG\espeak-ng.exe"
KOKORO_VOICES = {
    "customer": ("af_bella", 1.03),  # Anna: warm American-English female voice.
    "business": ("am_michael", 0.96),  # Ralph: calm American-English male voice.
}
# Kokoro runs locally on CPU.  A short spoken preview feels natural and starts
# promptly; the complete evidence-backed answer remains visible in chat.
MAX_SPOKEN_REPLY_CHARS = 180
_kokoro_pipeline: Any | None = None
_kokoro_lock = Lock()
_kokoro_render_lock = Lock()


def _groq_request(
    endpoint: str,
    *,
    json_payload: dict[str, Any] | None = None,
    files: dict[str, tuple[str, bytes, str]] | None = None,
    data: dict[str, str] | None = None,
) -> httpx.Response:
    """Call Groq using the configured primary/fallback keys without logging them."""

    keys = groq_api_keys()
    if not keys:
        raise VoiceServiceError("Voice is not configured. Set a Groq API key.")
    response: httpx.Response | None = None
    try:
        with httpx.Client(timeout=MODEL_TIMEOUT_SECONDS) as client:
            for position, key in enumerate(keys, start=1):
                response = client.post(
                    f"{GROQ_API_BASE_URL.rstrip('/')}{endpoint}",
                    headers={"Authorization": f"Bearer {key}"},
                    json=json_payload,
                    files=files,
                    data=data,
                )
                if response.status_code not in FAILOVER_STATUSES or position == len(keys):
                    break
    except httpx.HTTPError as exc:
        raise VoiceServiceError("The speech provider did not respond. Please try again.") from exc

    if response is None or response.status_code >= 400:
        status = response.status_code if response is not None else "unavailable"
        raise VoiceServiceError(f"The speech provider could not complete this request ({status}).")
    return response


def transcribe_audio(audio_data: bytes, mime_type: str, filename: str = "voice.webm") -> str:
    """Transcribe a browser recording through Groq Whisper."""

    if not audio_data:
        raise ValueError("No audio was provided.")
    response = _groq_request(
        "/audio/transcriptions",
        files={"file": (filename, audio_data, mime_type)},
        data={
            "model": TRANSCRIPTION_MODEL,
            "response_format": "json",
            "temperature": "0",
            "prompt": "Stockline fashion and retail assistant conversation.",
        },
    )
    transcript = str(response.json().get("text", "")).strip()
    if not transcript:
        raise VoiceServiceError("Speech recognition returned no spoken text. Please try again.")
    return transcript


def _kokoro_pipeline_instance() -> Any:
    """Lazy-load one CPU pipeline and cache local model assets in the project."""

    global _kokoro_pipeline
    if _kokoro_pipeline is not None:
        return _kokoro_pipeline
    with _kokoro_lock:
        if _kokoro_pipeline is not None:
            return _kokoro_pipeline
        try:
            os.environ.setdefault("ESPEAKNG_RUNTIME_EXECUTABLE", KOKORO_ESPEAK_EXECUTABLE)
            from pykokoro import KokoroSynthesizer, SynthesisConfig

            _kokoro_pipeline = KokoroSynthesizer(
                SynthesisConfig(
                    cache_dir=KOKORO_CACHE_DIR,
                    long_text_split="sentence",
                )
            )
            return _kokoro_pipeline
        except Exception as exc:
            raise VoiceServiceError(
                "The local Kokoro voice model could not start. Check its local model download."
            ) from exc


def _split_local_tts(text: str, limit: int = 420) -> list[str]:
    """Keep local inference responsive while preserving sentence boundaries."""

    remaining = " ".join(text.split())
    chunks: list[str] = []
    while remaining:
        if len(remaining) <= limit:
            chunks.append(remaining)
            break
        boundary = max(remaining.rfind(mark, 0, limit + 1) for mark in (". ", "! ", "? ", "; ", ", ", " "))
        boundary = limit if boundary <= 0 else boundary + 1
        chunks.append(remaining[:boundary].strip())
        remaining = remaining[boundary:].strip()
    return chunks


def spoken_reply_excerpt(text: str, limit: int = MAX_SPOKEN_REPLY_CHARS) -> str:
    """Keep voice playback concise without shortening the on-screen answer.

    Local speech is intentionally a companion to the full chat response.  The
    browser receives every word of the grounded answer, while this function
    selects a brief, complete opening for responsive playback.
    """

    normalized = " ".join(text.split())
    if len(normalized) <= limit:
        return normalized
    boundary = max(normalized.rfind(mark, 0, limit + 1) for mark in (". ", "! ", "? "))
    if boundary > 0:
        return normalized[: boundary + 1].strip()
    word_boundary = normalized.rfind(" ", 0, limit + 1)
    return normalized[: word_boundary if word_boundary > 0 else limit].strip()


def full_speech_chunks(text: str, limit: int = 180) -> list[str]:
    """Divide a full reply into small, naturally spoken sentence groups.

    Each group can be rendered and played while the next one is being prepared,
    allowing the UI to reveal the matching text in time with the full response.
    """

    normalized = " ".join(text.split())
    if not normalized:
        return []
    sentences = [part.strip() for part in re.split(r"(?<=[.!?])\s+", normalized) if part.strip()]
    chunks: list[str] = []
    current = ""
    for sentence in sentences or [normalized]:
        if len(sentence) > limit:
            if current:
                chunks.append(current)
                current = ""
            chunks.extend(_split_local_tts(sentence, limit=limit))
            continue
        proposed = f"{current} {sentence}".strip()
        if current and len(proposed) > limit:
            chunks.append(current)
            current = sentence
        else:
            current = proposed
    if current:
        chunks.append(current)
    return chunks


def warm_local_voice() -> None:
    """Load and prime the local speech session before the first user speaks.

    This is intentionally called from a background startup thread so backend
    readiness and text chat never wait for ONNX/Kokoro initialisation.
    """

    _kokoro_audio_wav("Ready.", "customer")


def _kokoro_audio_wav(text: str, experience: str) -> bytes:
    """Render the response locally using one intentionally distinct voice per persona."""

    # The CPU ONNX model is deliberately single-flight.  Queuing several long
    # requests makes every caller wait; callers instead receive the browser
    # fallback immediately while a single local render finishes.
    if not _kokoro_render_lock.acquire(blocking=False):
        raise VoiceServiceError("The local voice is already preparing another response.")
    try:
        voice, _speed = KOKORO_VOICES[experience]
        synthesizer = _kokoro_pipeline_instance()
        rendered = [
            synthesizer.synthesize_text(chunk, language="en-us", voice=voice)
            for chunk in _split_local_tts(text)
        ]
        segments = [np.asarray(result.audio, dtype=np.float32) for result in rendered]
        sample_rates = {int(result.sample_rate) for result in rendered}
    except Exception as exc:
        raise VoiceServiceError("The local Kokoro voice could not generate speech.") from exc
    finally:
        _kokoro_render_lock.release()
    if not segments or len(sample_rates) != 1:
        raise VoiceServiceError("The local Kokoro voice generated no audio.")

    sample_rate = sample_rates.pop()
    silence = np.zeros(int(sample_rate * 0.12), dtype=np.float32)
    waveform = np.concatenate([part for pair in zip(segments, [silence] * len(segments)) for part in pair][:-1])
    pcm = (np.clip(waveform, -1.0, 1.0) * 32767).astype("<i2").tobytes()
    output = io.BytesIO()
    with wave.open(output, "wb") as writer:
        writer.setnchannels(1)
        writer.setsampwidth(2)
        writer.setframerate(sample_rate)
        writer.writeframes(pcm)
    return output.getvalue()


def synthesize_speech(text: str, experience: str) -> dict[str, str]:
    """Generate zero-cost local Kokoro speech for Anna or Ralph."""

    if not text.strip():
        raise ValueError("Cannot speak an empty response.")
    if experience not in {"customer", "business"}:
        raise ValueError("Experience must be customer or business.")
    audio_content = _kokoro_audio_wav(text.strip(), experience)
    return {
        "audio_base64": base64.b64encode(audio_content).decode("ascii"),
        "audio_mime_type": "audio/wav",
    }
