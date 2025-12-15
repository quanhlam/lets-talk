#!/usr/bin/env python3
"""
MINIMAL OpenAI Realtime API Example
=====================================

This is the SIMPLEST possible example.
Just sends a text message and receives audio response.

Usage:
    export OPENAI_API_KEY="sk-..."
    pip install websockets
    python minimal_example.py
"""

import asyncio
import base64
import json
import os

try:
    import websockets
except ImportError:
    print("Run: pip install websockets")
    exit(1)

API_KEY = os.environ.get("OPENAI_API_KEY", "")
WS_URL = "wss://api.openai.com/v1/realtime?model=gpt-4o-realtime-preview-2024-10-01"


async def main():
    if not API_KEY:
        print("❌ Set OPENAI_API_KEY environment variable")
        return
    
    print("🔌 Connecting to OpenAI Realtime API...")
    
    async with websockets.connect(
        WS_URL,
        extra_headers={
            "Authorization": f"Bearer {API_KEY}",
            "OpenAI-Beta": "realtime=v1"
        }
    ) as ws:
        # 1. Wait for connection
        msg = json.loads(await ws.recv())
        print(f"✅ {msg['type']}")
        
        # 2. Configure session
        await ws.send(json.dumps({
            "type": "session.update",
            "session": {
                "modalities": ["text", "audio"],
                "voice": "alloy",
                "output_audio_format": "pcm16"
            }
        }))
        msg = json.loads(await ws.recv())
        print(f"✅ {msg['type']}")
        
        # 3. Send a text message
        await ws.send(json.dumps({
            "type": "conversation.item.create",
            "item": {
                "type": "message",
                "role": "user",
                "content": [{"type": "input_text", "text": "Say 'Hello world' in a cheerful voice!"}]
            }
        }))
        print("📤 Sent message")
        
        # 4. Request response
        await ws.send(json.dumps({
            "type": "response.create",
            "response": {"modalities": ["text", "audio"]}
        }))
        print("📤 Requested response")
        
        # 5. Receive response
        audio_data = bytearray()
        transcript = ""
        
        print("\n📥 Receiving...\n")
        
        while True:
            try:
                msg = json.loads(await asyncio.wait_for(ws.recv(), timeout=15))
                t = msg.get("type", "")
                
                if t == "response.audio.delta":
                    # ⭐ THIS IS THE AUDIO DATA! ⭐
                    chunk = base64.b64decode(msg["delta"])
                    audio_data.extend(chunk)
                    print(f"   🔊 Received {len(chunk)} bytes of audio")
                    
                elif t == "response.audio_transcript.delta":
                    transcript += msg.get("delta", "")
                    
                elif t == "response.done":
                    break
                    
            except asyncio.TimeoutError:
                break
        
        # 6. Show results
        print(f"\n" + "="*50)
        print(f"📝 Transcript: {transcript}")
        print(f"🔊 Audio: {len(audio_data)} bytes")
        print(f"⏱️ Duration: {len(audio_data) / (24000 * 2):.2f} seconds")
        
        # 7. Save audio
        if audio_data:
            with open("output.raw", "wb") as f:
                f.write(audio_data)
            print(f"\n💾 Saved to output.raw")
            print(f"   Play: ffplay -f s16le -ar 24000 -ac 1 output.raw")
            print(f"   Or convert: ffmpeg -f s16le -ar 24000 -ac 1 -i output.raw output.wav")


if __name__ == "__main__":
    asyncio.run(main())

