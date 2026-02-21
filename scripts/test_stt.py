"""Test script for the Speech-to-Text service.

Tests both Deepgram and Groq Whisper transcription
with a small synthesized audio or a local file.
"""
import sys
import asyncio
import logging

# Setup path
sys.path.insert(0, ".")

from app.services.stt_service import STTService, STTResult
from app.config import settings


async def test_stt():
    print("=" * 60)
    print("Speech-to-Text Service Test")
    print("=" * 60)
    
    # Check API keys
    print(f"\nProviders configured:")
    print(f"  Deepgram API key: {'✅ Set' if settings.deepgram_api_key else '❌ Not set'}")
    print(f"  Groq API key:     {'✅ Set' if settings.groq_api_key else '❌ Not set'}")
    
    if not settings.deepgram_api_key and not settings.groq_api_key:
        print("\n⚠️  No STT API keys configured! Set DEEPGRAM_API_KEY in .env")
        return
    
    # Test with a small OGG file if available
    import os
    test_files = ["test_audio.ogg", "test_audio.mp3", "test_audio.wav"]
    audio_bytes = None
    mime_type = "audio/ogg"
    
    for fname in test_files:
        if os.path.exists(fname):
            with open(fname, "rb") as f:
                audio_bytes = f.read()
            ext = fname.rsplit(".", 1)[-1]
            mime_map = {"ogg": "audio/ogg", "mp3": "audio/mpeg", "wav": "audio/wav"}
            mime_type = mime_map.get(ext, "audio/ogg")
            print(f"\n📁 Using test file: {fname} ({len(audio_bytes)} bytes)")
            break
    
    if not audio_bytes:
        print("\n📁 No test audio file found.")
        print("   To test, place a file named 'test_audio.ogg' (or .mp3/.wav)")
        print("   in the project root and run this script again.")
        print("\n   Testing error handling with empty audio...")
        
        # Test error handling
        result = await STTService.transcribe(b"", "audio/ogg")
        print(f"   Empty audio result: success={result.success}, error='{result.error}'")
        assert not result.success, "Empty audio should fail"
        print("   ✅ Error handling works correctly!")
        
        # Test with tiny fake audio
        result = await STTService.transcribe(b"x" * 50, "audio/ogg")
        print(f"   Tiny audio result: success={result.success}, error='{result.error}'")
        assert not result.success, "Tiny audio should fail"
        print("   ✅ Size validation works correctly!")
        return
    
    # Run transcription
    print("\n🎙️  Transcribing...")
    result = await STTService.transcribe(audio_bytes, mime_type)
    
    print(f"\n📊 Result:")
    print(f"   Success:    {result.success}")
    print(f"   Text:       {result.text[:200] if result.text else '(empty)'}")
    print(f"   Provider:   {result.provider}")
    print(f"   Confidence: {result.confidence:.2f}")
    print(f"   Language:   {result.language}")
    print(f"   Duration:   {result.duration_seconds:.1f}s")
    if result.error:
        print(f"   Error:      {result.error}")
    
    if result.success:
        print("\n✅ Transcription successful!")
    else:
        print("\n❌ Transcription failed")


if __name__ == "__main__":
    asyncio.run(test_stt())
