"""
Thread-safe state management for Saras.
"""

import threading


class RobotState:
    def __init__(self):
        self.emotion = 0
        self.speaking = False
        self.listening = False
        self.thinking = False
        self.status_text = "Ready"
        self.lock = threading.Lock()

    def set_emotion(self, emotion_name):
        emotions = {
            "happy": 0,
            "surprised": 1,
            "sad": 2,
            "neutral": 3,
            "excited": 4,
            "shy": 5,
        }
        with self.lock:
            self.emotion = emotions.get(emotion_name.lower(), 0)

    def set_status(self, status):
        with self.lock:
            self.status_text = status
