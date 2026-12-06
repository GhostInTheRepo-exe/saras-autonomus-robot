"""
Piper neural Text-to-Speech wrapper with console fallback.
"""

import os
import sounddevice as sd
from saras.config import PIPER_MODEL

try:
    import piper
    PIPER_AVAILABLE = True
except ImportError:
    PIPER_AVAILABLE = False
    print("Piper not available")


class TextToSpeech:
    def __init__(self, state, stop_event):
        self.state = state
        self.stop_event = stop_event
        self.piper_voice = None

    def init_piper(self):
        if not PIPER_AVAILABLE:
            return False
        if not os.path.exists(PIPER_MODEL):
            print("Piper model not found:", PIPER_MODEL)
            return False
        try:
            self.piper_voice = piper.PiperVoice.load(PIPER_MODEL)
            print("Piper TTS initialized")
            return True
        except Exception as e:
            print(f"Piper init failed: {e}")
            return False

    def speak(self, text):
        if not text:
            return
        if not self.piper_voice:
            print("[NO TTS]:", text)
            return

        print("Speaking:", text)
        self.state.set_status("Speaking...")
        self.state.speaking = True
        try:
            audio_gen = self.piper_voice.synthesize(text)
            first = next(audio_gen)
            sr = first.sample_rate
            ch = first.sample_channels
            with sd.RawOutputStream(samplerate=sr, channels=ch, dtype="int16") as stream:
                stream.write(first.audio_int16_bytes)
                for chunk in audio_gen:
                    if self.stop_event.is_set():
                        break
                    stream.write(chunk.audio_int16_bytes)
        except Exception as e:
            print("TTS error:", e)
        finally:
            self.state.speaking = False
            self.state.set_status("Ready")
