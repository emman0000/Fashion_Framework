import os
from functools import lru_cache

from google import genai
from google.genai import types


TRANSCRIPTION_MODEL = "gemini-3.5-transcribe"
TTS_MODEL = "gemini-3.8-flash-tts"


@lru_cache(maxsize=1)
def get_genai_client():
    api_key = os.getenv("GOOGLE_API_KEY")

    if not api_key:
        raise RuntimeError("GOOGLE_API_KEY is not configured.")

    return genai.Client(api_key=api_key)


def transcribe_audio(audio_data: bytes, mime_type: str) -> str:
    """Convert uploaded speech into text."""

    if not audio_data:
        raise ValueError("No audio data was provided.")

    client = get_genai_client()

    response = client.models.generate_content(
        model=TRANSCRIPTION_MODEL,
        contents=[
            types.Part.from_bytes(
                data=audio_data,
                mime_type=mime_type,
            ),
            "Transcribe this audio verbatim. Return only the spoken words.",
        ],
    )

    transcript = (response.text or "").strip()

    if not transcript:
        raise RuntimeError(
            "Speech recognition returned an empty transcript."
        )

    return transcript


def synthesize_speech(text: str, experience: str) -> dict:
    """Convert an agent response into spoken audio."""

    if not text.strip():
        raise ValueError("Cannot generate speech from empty text.")
        if experience == "customer":
            voice_name = "Kore"
        speaking_style = (
            "Speak in polished British English. "
            "Use a confident, intelligent, charismatic female voice. "
            "Sound warm, expressive, perceptive and fashion-conscious. "
            "Speak naturally, with an engaging editorial rhythm."
        )

    elif experience == "business":
        voice_name = "Algenib"
        speaking_style = (
            "Speak in polished British English. "
            "Use a deep, composed, authoritative male voice. "
            "Sound sophisticated, measured and commercially astute. "
            "Speak with executive gravitas, calm confidence and precision."
        )

    else:
        raise ValueError(
            "Experience must be customer or business."
        )

    client = get_genai_client()

    interaction = client.interactions.create(
        model=TTS_MODEL,
        input=[{
            "type": "user_input",
            "content": [{
                "type": "text",
                "text": text,
                "annotations": [{
                    "type": "speech_metadata",
                    "style": speaking_style,
                }],
            }],
        }],
        response_format={"type": "audio"},
        generation_config={
            "speech_config": [{
                "voice": voice_name,
            }]
        },
    )

    audio = interaction.output_audio

    if not audio or not audio.data:
        raise RuntimeError(
            "Speech generation returned no audio."
        )

    return {
        "audio_base64": audio.data,
        "audio_mime_type": audio.mime_type or "audio/wav",
    }
