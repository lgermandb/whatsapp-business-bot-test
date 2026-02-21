"""Speech-to-Text service with multi-provider support.

Supports Deepgram (primary, accurate) and Groq Whisper (fallback, fast)
via direct REST API calls — no external SDKs needed.
"""

import io
from dataclasses import dataclass, field
from typing import Optional

import httpx

from app.config import settings
from app.utils.logger import setup_logger

logger = setup_logger(__name__)

# Max file size: 25 MB (WhatsApp voice notes are typically much smaller)
MAX_FILE_SIZE_BYTES = 25 * 1024 * 1024


@dataclass
class STTResult:
    """Result of a speech-to-text transcription."""
    text: str = ""
    confidence: float = 0.0
    provider: str = ""
    language: str = ""
    duration_seconds: float = 0.0
    error: str = ""

    @property
    def success(self) -> bool:
        return bool(self.text and not self.error)


class STTService:
    """Speech-to-text with Deepgram (primary) and Groq Whisper (fallback)."""

    @classmethod
    async def transcribe(
        cls,
        audio_bytes: bytes,
        mime_type: str = "audio/ogg",
    ) -> STTResult:
        """
        Transcribe audio bytes to text.

        Tries Deepgram first, then Groq Whisper, then returns an error result.

        Args:
            audio_bytes: Raw audio bytes
            mime_type: MIME type of the audio (e.g., audio/ogg, audio/mp3)

        Returns:
            STTResult with transcription or error
        """
        # Validate file size
        if len(audio_bytes) > MAX_FILE_SIZE_BYTES:
            size_mb = len(audio_bytes) / (1024 * 1024)
            logger.warning(f"Audio too large: {size_mb:.1f} MB (max {MAX_FILE_SIZE_BYTES / (1024*1024):.0f} MB)")
            return STTResult(error=f"Audio file too large ({size_mb:.1f} MB)")

        if len(audio_bytes) < 100:
            logger.warning(f"Audio too small: {len(audio_bytes)} bytes")
            return STTResult(error="Audio file too small or empty")

        logger.info(f"Transcribing audio: {len(audio_bytes)} bytes, type={mime_type}")

        # Try Deepgram first
        if settings.deepgram_api_key:
            result = await cls._call_deepgram(audio_bytes, mime_type)
            if result and result.success:
                return result
            logger.warning("Deepgram failed, trying Groq Whisper fallback...")

        # Try Groq Whisper as fallback
        if settings.groq_api_key:
            result = await cls._call_groq_whisper(audio_bytes, mime_type)
            if result and result.success:
                return result
            logger.warning("Groq Whisper also failed")

        # Both failed
        error_msg = "No STT providers available" if not (settings.deepgram_api_key or settings.groq_api_key) else "All STT providers failed"
        logger.error(error_msg)
        return STTResult(error=error_msg)

    @classmethod
    async def _call_deepgram(
        cls,
        audio_bytes: bytes,
        mime_type: str,
    ) -> Optional[STTResult]:
        """
        Call Deepgram Nova-3 pre-recorded API.

        Sends raw audio bytes as POST body to Deepgram's REST API.
        """
        try:
            url = "https://api.deepgram.com/v1/listen"
            params = {
                "model": "nova-3",
                "language": "multi",        # Auto-detect language
                "smart_format": "true",      # Punctuation, capitalization
                "punctuate": "true",
                "utterances": "false",
            }

            headers = {
                "Authorization": f"Token {settings.deepgram_api_key}",
                "Content-Type": mime_type,
            }

            async with httpx.AsyncClient(timeout=30) as client:
                response = await client.post(
                    url,
                    params=params,
                    headers=headers,
                    content=audio_bytes,
                )

            if response.status_code == 200:
                data = response.json()
                results = data.get("results", {})
                channels = results.get("channels", [])

                if channels:
                    alternatives = channels[0].get("alternatives", [])
                    if alternatives:
                        best = alternatives[0]
                        text = best.get("transcript", "").strip()
                        confidence = best.get("confidence", 0.0)

                        # Get detected language
                        detected_lang = channels[0].get("detected_language", "")

                        # Get duration from metadata
                        metadata = results.get("metadata", data.get("metadata", {}))
                        duration = metadata.get("duration", 0.0)

                        logger.info(
                            f"Deepgram OK: '{text[:80]}...' "
                            f"(confidence={confidence:.2f}, lang={detected_lang}, "
                            f"duration={duration:.1f}s)"
                        )

                        return STTResult(
                            text=text,
                            confidence=confidence,
                            provider="deepgram",
                            language=detected_lang,
                            duration_seconds=duration,
                        )

                logger.warning("Deepgram returned empty transcription")
                return STTResult(error="Empty transcription", provider="deepgram")

            elif response.status_code == 401:
                logger.error("Deepgram: Invalid API key")
                return None

            elif response.status_code == 429:
                logger.warning("Deepgram: Rate limited")
                return None

            else:
                logger.error(f"Deepgram error: {response.status_code} - {response.text[:300]}")
                return None

        except Exception as e:
            logger.error(f"Deepgram exception: {type(e).__name__}: {e}")
            return None

    @classmethod
    async def _call_groq_whisper(
        cls,
        audio_bytes: bytes,
        mime_type: str,
    ) -> Optional[STTResult]:
        """
        Call Groq Whisper Large v3 Turbo API (OpenAI-compatible).

        Sends audio as multipart/form-data.
        """
        try:
            # Map MIME type to file extension for the filename
            ext_map = {
                "audio/ogg": "ogg",
                "audio/mpeg": "mp3",
                "audio/mp3": "mp3",
                "audio/wav": "wav",
                "audio/mp4": "m4a",
                "audio/aac": "aac",
                "audio/amr": "amr",
                "audio/ogg; codecs=opus": "ogg",
            }
            ext = ext_map.get(mime_type, "ogg")
            filename = f"audio.{ext}"

            url = "https://api.groq.com/openai/v1/audio/transcriptions"

            headers = {
                "Authorization": f"Bearer {settings.groq_api_key}",
            }

            # Multipart form data
            files = {
                "file": (filename, audio_bytes, mime_type),
            }
            data = {
                "model": "whisper-large-v3-turbo",
                "response_format": "verbose_json",
            }

            async with httpx.AsyncClient(timeout=60) as client:
                response = await client.post(
                    url,
                    headers=headers,
                    files=files,
                    data=data,
                )

            if response.status_code == 200:
                result = response.json()
                text = result.get("text", "").strip()
                language = result.get("language", "")
                duration = result.get("duration", 0.0)

                logger.info(
                    f"Groq Whisper OK: '{text[:80]}...' "
                    f"(lang={language}, duration={duration:.1f}s)"
                )

                return STTResult(
                    text=text,
                    confidence=0.9,  # Whisper doesn't return confidence scores
                    provider="groq_whisper",
                    language=language,
                    duration_seconds=duration,
                )

            elif response.status_code == 429:
                logger.warning("Groq Whisper: Rate limited")
                return None

            else:
                logger.error(f"Groq Whisper error: {response.status_code} - {response.text[:300]}")
                return None

        except Exception as e:
            logger.error(f"Groq Whisper exception: {type(e).__name__}: {e}")
            return None
