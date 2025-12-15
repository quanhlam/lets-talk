#!/usr/bin/env python3
"""
Voice Chat with OpenAI Realtime API
====================================

Press ENTER to start/stop recording, then hear the AI respond!

Requirements:
    uv pip install sounddevice numpy websockets python-dotenv
"""

import os
import sys
import json
import asyncio
import base64
import numpy as np
import sounddevice as sd
from dotenv import load_dotenv

try:
    import websockets
except ImportError:
    print("Run: uv pip install websockets")
    sys.exit(1)

load_dotenv()

# Configuration
OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY", "")
MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-realtime-preview-2024-10-01")

# Audio settings
SAMPLE_RATE = 24000
CHANNELS = 1
DTYPE = np.int16


async def record_audio(duration_seconds: float = None) -> bytes:
    """Record audio from microphone. If duration is None, records until stopped."""
    print("🔴 Recording... (press ENTER to stop)")
    
    audio_chunks = []
    stop_event = asyncio.Event()
    
    def callback(indata, frames, time, status):
        if status:
            print(f"⚠️ {status}")
        audio_chunks.append(indata.copy())
    
    # Start recording in background
    stream = sd.InputStream(
        samplerate=SAMPLE_RATE,
        channels=CHANNELS,
        dtype=DTYPE,
        callback=callback,
        blocksize=int(SAMPLE_RATE * 0.1)
    )
    
    with stream:
        # Wait for ENTER key
        await asyncio.get_event_loop().run_in_executor(None, input)
    
    print("⏹️  Stopped recording")
    
    if audio_chunks:
        audio_data = np.concatenate(audio_chunks)
        return audio_data.tobytes()
    return b""


def play_audio(audio_bytes: bytes):
    """Play audio through speakers"""
    if not audio_bytes:
        return
    audio_array = np.frombuffer(audio_bytes, dtype=DTYPE)
    sd.play(audio_array, SAMPLE_RATE)
    sd.wait()


async def voice_chat():
    """Main voice chat function"""
    if not OPENAI_API_KEY:
        print("❌ Set OPENAI_API_KEY environment variable")
        return
    
    url = f"wss://api.openai.com/v1/realtime?model={MODEL}"
    headers = {
        "Authorization": f"Bearer {OPENAI_API_KEY}",
        "OpenAI-Beta": "realtime=v1"
    }
    
    print(f"🔌 Connecting to OpenAI Realtime API...")
    
    async with websockets.connect(url, additional_headers=headers) as ws:
        # Wait for session.created
        msg = json.loads(await ws.recv())
        print(f"✅ Connected! ({msg['type']})")
        
        # Configure session
        await ws.send(json.dumps({
            "type": "session.update",
            "session": {
                "modalities": ["text", "audio"],
                "voice": "alloy",
                "input_audio_format": "pcm16",
                "output_audio_format": "pcm16",
                "input_audio_transcription": {"model": "whisper-1"},
                "turn_detection": None
            }
        }))
        msg = json.loads(await ws.recv())
        print(f"✅ Session configured ({msg['type']})")
        
        print("\n" + "="*50)
        print("🎙️  VOICE CHAT READY!")
        print("="*50)
        print("  Press ENTER to start recording")
        print("  Press ENTER again to stop and send")
        print("  Type 'quit' and ENTER to exit")
        print("="*50 + "\n")
        
        while True:
            # Wait for user to start recording
            user_input = await asyncio.get_event_loop().run_in_executor(None, input, "Press ENTER to record (or 'quit'): ")
            
            if user_input.lower() == 'quit':
                break
            
            # Record audio
            audio_bytes = await record_audio()
            
            if not audio_bytes:
                print("No audio recorded")
                continue
            
            print(f"📤 Sending {len(audio_bytes)} bytes of audio...")
            
            # Send audio
            base64_audio = base64.b64encode(audio_bytes).decode('utf-8')
            await ws.send(json.dumps({
                "type": "input_audio_buffer.append",
                "audio": base64_audio
            }))
            
            # Commit and request response
            await ws.send(json.dumps({"type": "input_audio_buffer.commit"}))
            await ws.send(json.dumps({
                "type": "response.create",
                "response": {"modalities": ["text", "audio"]}
            }))
            
            # Receive response
            print("\n🤖 AI Response:")
            response_audio = bytearray()
            transcript = ""
            
            while True:
                try:
                    msg = json.loads(await asyncio.wait_for(ws.recv(), timeout=30))
                    event_type = msg.get("type", "")
                    
                    if event_type == "response.audio.delta":
                        chunk = base64.b64decode(msg["delta"])
                        response_audio.extend(chunk)
                        
                    elif event_type == "response.audio_transcript.delta":
                        delta = msg.get("delta", "")
                        transcript += delta
                        print(delta, end="", flush=True)
                        
                    elif event_type == "conversation.item.input_audio_transcription.completed":
                        user_text = msg.get("transcript", "")
                        if user_text:
                            print(f"\n🎤 (You said: {user_text})")
                        
                    elif event_type == "response.done":
                        print("\n")
                        break
                        
                    elif event_type == "error":
                        print(f"\n❌ Error: {msg.get('error', {})}")
                        break
                        
                except asyncio.TimeoutError:
                    print("\n⏰ Response timeout")
                    break
            
            # Play the audio response
            if response_audio:
                print("🔊 Playing response...")
                play_audio(bytes(response_audio))
                print("✅ Done!\n")
    
    print("👋 Goodbye!")


if __name__ == "__main__":
    asyncio.run(voice_chat())
