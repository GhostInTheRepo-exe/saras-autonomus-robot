"""
Configuration constants, pin mappings, and keywords for Saras.
"""

import os
from dotenv import load_dotenv

os.environ["ORT_DISABLE_GPU"] = "1"
load_dotenv()

# AI Models & API Keys
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
OLLAMA_MODEL = "gemma3:2b"
OPENROUTER_MODEL = "gpt-oss-20b"

# Speech Paths & Audio Settings
MODEL_PATH = "/home/piyush/Documents/saras/vosk_models/vosk-model-en-in-0.5"
PIPER_MODEL = "/home/piyush/Documents/saras/piper_models/en_US-hfc_female-medium.onnx"
DEVICE_INDEX = 1
INPUT_SR = 44100
TARGET_SR = 16000

# Display Settings
WIDTH, HEIGHT = 800, 400
FPS = 60

# Wake Words
WAKE_WORDS = ["saras", "hey saras", "robot", "hey robot", "lingesan", "groot"]

# Ultrasonic Sensor Config (HC-SR04)
ULTRASONIC_CONFIG = {
    "LEFT_SENSOR": {"TRIG": 17, "ECHO": 27},
    "RIGHT_SENSOR": {"TRIG": 5, "ECHO": 6},
    "OBSTACLE_DISTANCE_CM": 30,
    "WARNING_DISTANCE_CM": 50,
}

# Motor Driver Pins (L298N)
# Note: GPIO 27 is shared with LEFT_SENSOR ECHO in original wiring; reassign if needed.
MOTOR_CONFIG = {
    "GPIOZERO": {
        "LEFT_FWD": 23,
        "LEFT_BWD": 24,
        "RIGHT_FWD": 27,
        "RIGHT_BWD": 22,
        "ENABLE_LEFT": 18,
        "ENABLE_RIGHT": 13,
    },
    "GPIO": {
        "LEFT_MOTOR_FWD": 23,
        "LEFT_MOTOR_BWD": 24,
        "RIGHT_MOTOR_FWD": 27,
        "RIGHT_MOTOR_BWD": 22,
        "ENABLE_LEFT": 18,
        "ENABLE_RIGHT": 13,
    },
}

# Movement Durations (seconds)
FORWARD_DURATION = 7.0
BACKWARD_DURATION = 7.0
TURN_DURATION = 0.5
ROTATE360_DURATION = 3.0

MOVEMENT_KEYWORDS = {
    "forward": ["forward", "ahead", "move forward", "go forward", "go ahead"],
    "backward": ["backward", "back", "reverse", "move back", "go back"],
    "left": ["left", "turn left", "go left"],
    "right": ["right", "turn right", "go right"],
    "stop": ["stop", "halt", "freeze", "stay"],
    "rotate360": ["rotate 360", "spin", "turn around", "rotate around"],
}

# UI Colors
SKY_BLUE = (135, 206, 235)
FACE_BLUE = (100, 180, 230)
EYE_COLOR = (30, 30, 40)
EYE_SHINE = (150, 220, 255)
BLUSH_PINK = (255, 150, 180)
MOUTH_COLOR = (20, 20, 30)
MOUTH_INSIDE = (255, 130, 160)
WARNING_COLOR = (255, 200, 0)
DANGER_COLOR = (255, 100, 100)

EMOTIONS = ["Happy", "Surprised", "Sad", "Neutral", "Excited", "Shy"]
