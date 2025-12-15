import os
import json
import asyncio
import websockets
from websockets.exceptions import InvalidStatus
from dotenv import load_dotenv

load_dotenv()

# Configuration
OPENAI_API_KEY = os.environ["OPENAI_API_KEY"]
USE_AZURE = os.getenv("USE_AZURE", "false").lower() == "true"

if USE_AZURE:
    # Azure OpenAI configuration
    AZURE_ENDPOINT = os.environ["OPENAI_BASE_URL"].rstrip("/")
    AZURE_DEPLOYMENT = os.environ["OPENAI_MODEL"]
    API_VERSION = os.getenv("AZURE_OPENAI_API_VERSION", "2024-10-01-preview")
    
    wss_base = AZURE_ENDPOINT.replace("https://", "wss://")
    WS_URL = f"{wss_base}/openai/realtime?api-version={API_VERSION}&deployment={AZURE_DEPLOYMENT}"
    headers = {"api-key": OPENAI_API_KEY}
else:
    # Standard OpenAI configuration
    MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-realtime-preview-2024-10-01")
    WS_URL = f"wss://api.openai.com/v1/realtime?model={MODEL}"
    headers = {
        "Authorization": f"Bearer {OPENAI_API_KEY}",
        "OpenAI-Beta": "realtime=v1"
    }


async def test_realtime():
    print(f"🔌 Connecting to {'Azure ' if USE_AZURE else ''}OpenAI Realtime API...")
    print(f"WS_URL: {WS_URL}")
    print(f"Headers: {list(headers.keys())}")  # Don't print actual key values

    try:
        async with websockets.connect(
            WS_URL,
            additional_headers=headers,
        ) as ws:
            # Wait for session.created
            msg = json.loads(await ws.recv())
            print(f"✅ {msg['type']}")

            # Send a user message
            await ws.send(json.dumps({
                "type": "conversation.item.create",
                "item": {
                    "type": "message",
                    "role": "user",
                    "content": [{"type": "input_text", "text": "Hello! Reply with a short greeting."}]
                }
            }))
            print("📤 Sent user message")

            # Request a response
            await ws.send(json.dumps({
                "type": "response.create",
                "response": {"modalities": ["text", "audio"]}
            }))
            print("📤 Requested response")

            # Receive events until response.done
            print("\n📥 Receiving response...\n")
            while True:
                event = json.loads(await ws.recv())
                event_type = event.get("type", "")
                
                if event_type == "response.audio_transcript.delta":
                    print(f"📝 {event.get('delta', '')}", end="", flush=True)
                elif event_type == "response.audio.delta":
                    pass  # Audio data (base64) - we just skip printing it
                elif event_type == "response.done":
                    print("\n\n✅ Response complete!")
                    break
                elif event_type == "error":
                    print(f"\n❌ Error: {event.get('error', {})}")
                    break
                    
    except InvalidStatus as e:
        print(f"\n❌ WebSocket connection rejected with HTTP {e.response.status_code}")
        print(f"Reason: {e.response.reason_phrase}")
        if hasattr(e.response, 'body') and e.response.body:
            print(f"Response Body: {e.response.body.decode('utf-8', errors='replace')}")
        raise


if __name__ == "__main__":
    asyncio.run(test_realtime())
