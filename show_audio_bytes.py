#!/usr/bin/env python3
"""
EDUCATIONAL SCRIPT: Understanding Audio Bytes
==============================================

This script shows you EXACTLY what audio data looks like at each stage.
Run this to understand what gets sent to GPT.
"""

import base64
import struct
import wave
import os

def main():
    print("\n" + "="*70)
    print("  📚 Understanding Audio Bytes - Educational Demo")
    print("="*70)
    
    # ==========================================================================
    # PART 1: What is PCM16 Audio?
    # ==========================================================================
    
    print("\n\n📖 PART 1: What is PCM16 Audio?\n")
    print("-" * 50)
    
    print("""
PCM = Pulse Code Modulation
16  = 16 bits per sample (2 bytes)

Audio is just numbers representing sound wave amplitude:
- Silence = 0
- Loud positive peak = +32767
- Loud negative peak = -32768

16kHz sample rate means 16,000 numbers per second.
""")
    
    # Create a simple sine wave (a pure tone)
    import math
    
    sample_rate = 16000  # 16 kHz
    frequency = 440      # 440 Hz = musical note A4
    duration = 0.1       # 100 milliseconds
    
    num_samples = int(sample_rate * duration)
    samples = []
    
    print(f"Creating a {frequency}Hz tone for {duration*1000}ms...")
    print(f"That's {num_samples} samples at {sample_rate}Hz\n")
    
    for i in range(num_samples):
        # Calculate sine wave value (between -1 and 1)
        t = i / sample_rate
        value = math.sin(2 * math.pi * frequency * t)
        
        # Scale to 16-bit range (-32768 to 32767)
        sample = int(value * 32767 * 0.5)  # 50% volume
        samples.append(sample)
    
    print("First 10 samples (raw numbers):")
    for i, s in enumerate(samples[:10]):
        bar = "█" * int(abs(s) / 3000) if s >= 0 else ""
        print(f"  Sample {i}: {s:>6}  {bar}")
    
    # ==========================================================================
    # PART 2: Converting to Bytes
    # ==========================================================================
    
    print("\n\n📖 PART 2: Converting Numbers to Bytes\n")
    print("-" * 50)
    
    print("""
Each sample (a number like 12345) must be stored as bytes.
16-bit = 2 bytes per sample
We use "little-endian" format (least significant byte first).
""")
    
    # Convert to bytes using struct
    audio_bytes = b""
    for sample in samples:
        # 'h' = signed short (16-bit), '<' = little-endian
        audio_bytes += struct.pack('<h', sample)
    
    print(f"Total samples: {len(samples)}")
    print(f"Total bytes: {len(audio_bytes)} (samples × 2)")
    print(f"\nFirst sample: {samples[0]}")
    print(f"As bytes: {audio_bytes[0]:02x} {audio_bytes[1]:02x} (hex)")
    print(f"As bytes: {audio_bytes[0]:08b} {audio_bytes[1]:08b} (binary)")
    
    # Show byte breakdown
    print("\nFirst 5 samples as bytes:")
    for i in range(5):
        sample = samples[i]
        byte1 = audio_bytes[i*2]
        byte2 = audio_bytes[i*2 + 1]
        print(f"  {sample:>6} → bytes: [{byte1:3}, {byte2:3}] or hex: [{byte1:02x}, {byte2:02x}]")
    
    # ==========================================================================
    # PART 3: Base64 Encoding
    # ==========================================================================
    
    print("\n\n📖 PART 3: Base64 Encoding for JSON\n")
    print("-" * 50)
    
    print("""
WebSocket messages are JSON (text), but audio is binary bytes.
Solution: Base64 encoding converts bytes → text characters.

Base64 uses 64 characters: A-Z, a-z, 0-9, +, /
Every 3 bytes become 4 characters (33% size increase).
""")
    
    # Encode to base64
    audio_base64 = base64.b64encode(audio_bytes).decode('utf-8')
    
    print(f"Original bytes: {len(audio_bytes)}")
    print(f"Base64 string:  {len(audio_base64)} characters")
    print(f"Size increase:  {len(audio_base64)/len(audio_bytes)*100:.1f}%")
    
    print(f"\nFirst 100 characters of base64:")
    print(f"  {audio_base64[:100]}...")
    
    # ==========================================================================
    # PART 4: The WebSocket Message
    # ==========================================================================
    
    print("\n\n📖 PART 4: The Actual WebSocket Message\n")
    print("-" * 50)
    
    import json
    
    # This is EXACTLY what gets sent to OpenAI
    message = {
        "type": "input_audio_buffer.append",
        "audio": audio_base64
    }
    
    json_string = json.dumps(message, indent=2)
    
    print("This is the EXACT message sent to OpenAI:\n")
    # Show truncated version
    truncated = json.dumps({
        "type": "input_audio_buffer.append",
        "audio": audio_base64[:50] + "..." + audio_base64[-20:]
    }, indent=2)
    print(truncated)
    
    print(f"\nFull message size: {len(json_string)} bytes")
    
    # ==========================================================================
    # PART 5: Decoding (What OpenAI Sends Back)
    # ==========================================================================
    
    print("\n\n📖 PART 5: Decoding Audio from OpenAI\n")
    print("-" * 50)
    
    print("""
OpenAI sends back audio in the same format:
1. Receive JSON with base64 audio
2. Decode base64 → bytes
3. Convert bytes → numbers (samples)
4. Play through speakers!
""")
    
    # Simulate receiving
    received_base64 = audio_base64  # Pretend we received this
    
    # Decode
    decoded_bytes = base64.b64decode(received_base64)
    
    # Convert back to samples
    decoded_samples = []
    for i in range(0, len(decoded_bytes), 2):
        sample = struct.unpack('<h', decoded_bytes[i:i+2])[0]
        decoded_samples.append(sample)
    
    print(f"Decoded {len(decoded_bytes)} bytes → {len(decoded_samples)} samples")
    print(f"\nOriginal first 5 samples: {samples[:5]}")
    print(f"Decoded first 5 samples:  {decoded_samples[:5]}")
    print(f"Match: {'✅ Yes!' if samples[:5] == decoded_samples[:5] else '❌ No'}")
    
    # ==========================================================================
    # PART 6: Save as WAV file (so you can listen!)
    # ==========================================================================
    
    print("\n\n📖 PART 6: Save as WAV File\n")
    print("-" * 50)
    
    output_file = "example_tone.wav"
    
    with wave.open(output_file, 'wb') as wav:
        wav.setnchannels(1)        # Mono
        wav.setsampwidth(2)        # 2 bytes = 16 bits
        wav.setframerate(16000)    # 16 kHz
        wav.writeframes(audio_bytes)
    
    print(f"✅ Saved to: {output_file}")
    print(f"   You can play this with any audio player!")
    print(f"   On macOS: afplay {output_file}")
    print(f"   On Linux: aplay {output_file}")
    
    # ==========================================================================
    # SUMMARY
    # ==========================================================================
    
    print("\n\n" + "="*70)
    print("  📋 SUMMARY: The Data Pipeline")
    print("="*70)
    
    print("""
    ┌─────────────────────────────────────────────────────────────────┐
    │  YOUR VOICE                                                      │
    │      │                                                           │
    │      ▼                                                           │
    │  Microphone captures sound waves                                 │
    │      │                                                           │
    │      ▼                                                           │
    │  ADC (Analog-to-Digital Converter) creates samples               │
    │  Example: [0, 4521, 8765, 12456, 15678, ...]                    │
    │      │                                                           │
    │      ▼                                                           │
    │  Pack as bytes (PCM16 = 2 bytes per sample)                     │
    │  Example: [0x00, 0x00, 0xa9, 0x11, 0x3d, 0x22, ...]             │
    │      │                                                           │
    │      ▼                                                           │
    │  Base64 encode (for JSON transport)                              │
    │  Example: "AACpETci..."                                          │
    │      │                                                           │
    │      ▼                                                           │
    │  Wrap in JSON and send via WebSocket                             │
    │  {"type": "input_audio_buffer.append", "audio": "AACpETci..."}  │
    │      │                                                           │
    │      ▼                                                           │
    │  ┌─────────────────────────────────────────────────────────────┐ │
    │  │                    OPENAI SERVER                            │ │
    │  │  1. Decode base64 → bytes                                   │ │
    │  │  2. Bytes → audio samples                                   │ │
    │  │  3. Whisper STT → "Hello, how are you?"                     │ │
    │  │  4. GPT-4o processes                                        │ │
    │  │  5. Response text → TTS audio                               │ │
    │  │  6. Audio → bytes → base64                                  │ │
    │  └─────────────────────────────────────────────────────────────┘ │
    │      │                                                           │
    │      ▼                                                           │
    │  Receive JSON with base64 audio                                  │
    │  {"type": "response.audio.delta", "delta": "//uQxAAA..."}       │
    │      │                                                           │
    │      ▼                                                           │
    │  Decode base64 → bytes → samples                                 │
    │      │                                                           │
    │      ▼                                                           │
    │  DAC (Digital-to-Analog) → Speaker                              │
    │      │                                                           │
    │      ▼                                                           │
    │  YOU HEAR GPT'S VOICE! 🔊                                        │
    └─────────────────────────────────────────────────────────────────┘
""")

    print("\n✅ Run the voice chat example:")
    print("   export OPENAI_API_KEY='sk-...'")
    print("   python openai_realtime_voice.py")


if __name__ == "__main__":
    main()

