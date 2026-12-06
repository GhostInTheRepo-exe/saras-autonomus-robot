"""
Vosk speech-to-text, wake-word detection, and audio resampling.
"""

import os
import json
import queue
import time
import numpy as np
import sounddevice as sd
from vosk import Model, KaldiRecognizer
from saras.config import MODEL_PATH, DEVICE_INDEX, INPUT_SR, TARGET_SR, WAKE_WORDS

try:
    import scipy.signal
    SCIPY_AVAILABLE = True
except ImportError:
    SCIPY_AVAILABLE = False
    print("scipy not available - audio resampling may fail")


def resample_audio(audio_int16, input_sr, target_sr):
    if input_sr == target_sr:
        return audio_int16
    if not SCIPY_AVAILABLE:
        print("Cannot resample: scipy not available")
        return audio_int16
    try:
        return scipy.signal.resample(
            audio_int16, int(len(audio_int16) * target_sr / input_sr)
        ).astype(np.int16)
    except Exception as e:
        print(f"Resampling failed: {e}")
        return audio_int16


class SpeechRecognizer:
    def __init__(self, state, stop_event):
        self.state = state
        self.stop_event = stop_event
        self.vosk_model = None
        self.recognizer = None
        self.audio_queue = queue.Queue()

    def init_vosk(self):
        if not os.path.exists(MODEL_PATH):
            print("Vosk model missing at:", MODEL_PATH)
            return False
        try:
            self.vosk_model = Model(MODEL_PATH)
            self.recognizer = KaldiRecognizer(self.vosk_model, TARGET_SR)
            print("Vosk initialized successfully")
            return True
        except Exception as e:
            print(f"Vosk initialization failed: {e}")
            return False

    def _audio_callback(self, indata, frames, time_info, status):
        if status:
            print(f"Audio callback status: {status}")
        self.audio_queue.put(bytes(indata))

    def _clear_queue(self):
        while not self.audio_queue.empty():
            try:
                self.audio_queue.get_nowait()
            except queue.Empty:
                break

    @staticmethod
    def detect_wake_word(text):
        text = (text or "").lower().strip()
        return any(w in text for w in WAKE_WORDS)

    def listen_for_wake_word(self):
        print("Waiting for wake word...")
        self.state.set_status("Waiting for wake word")
        self.state.listening = True

        try:
            with sd.RawInputStream(
                samplerate=INPUT_SR,
                blocksize=16000,
                device=DEVICE_INDEX,
                dtype="int16",
                channels=1,
                callback=self._audio_callback,
            ):
                while not self.stop_event.is_set():
                    try:
                        data = self.audio_queue.get(timeout=1.0)
                    except queue.Empty:
                        continue

                    audio_int16 = np.frombuffer(data, dtype=np.int16)
                    audio_int16 = resample_audio(audio_int16, INPUT_SR, TARGET_SR)

                    if self.recognizer.AcceptWaveform(audio_int16.tobytes()):
                        result = json.loads(self.recognizer.Result())
                        text = result.get("text", "")
                        if self.detect_wake_word(text):
                            print("WAKE WORD DETECTED:", text)
                            self.state.listening = False
                            self._clear_queue()
                            return True
        except Exception as e:
            print("Wake-word error:", e)
        finally:
            self.state.listening = False

        return False

    def listen_once(self, timeout_s=4.0):
        print("Listening for command...")
        self.state.set_status("Listening...")
        self.state.listening = True

        try:
            with sd.RawInputStream(
                samplerate=INPUT_SR,
                blocksize=16000,
                device=DEVICE_INDEX,
                dtype="int16",
                channels=1,
                callback=self._audio_callback,
            ):
                start_time = time.time()
                while not self.stop_event.is_set():
                    try:
                        data = self.audio_queue.get(timeout=1.0)
                    except queue.Empty:
                        if time.time() - start_time > timeout_s:
                            print("Timeout: no speech detected")
                            break
                        continue

                    audio_int16 = np.frombuffer(data, dtype=np.int16)
                    audio_int16 = resample_audio(audio_int16, INPUT_SR, TARGET_SR)

                    if self.recognizer.AcceptWaveform(audio_int16.tobytes()):
                        result = json.loads(self.recognizer.Result())
                        text = result.get("text", "")
                        if text:
                            print("User:", text)
                            self.state.listening = False
                            self._clear_queue()
                            return text
                        start_time = time.time()
        except Exception as e:
            print(f"Listening error: {e}")
        finally:
            self.state.listening = False

        return ""
