# Saras - Kawaii AI Robot

Saras is a Raspberry Pi-powered voice-interactive companion robot featuring offline wake-word detection, neural text-to-speech, local and cloud LLM integration, dual HC-SR04 ultrasonic obstacle avoidance, L298N PWM motor control, and an animated Pygame kawaii face display.

## Project Structure

```text
saras/
├── main.py                     # Main application entry point & UI loop
├── saras/
│   ├── __init__.py
│   ├── config.py               # Pin mappings, audio settings, models, and constants
│   ├── core/
│   │   ├── __init__.py
│   │   ├── state.py            # Thread-safe robot state and emotion tracking
│   │   └── controller.py       # Voice command routing and background AI loop
│   ├── hardware/
│   │   ├── __init__.py         # GPIO library detection (gpiozero / RPi.GPIO)
│   │   ├── ultrasonic.py       # Dual HC-SR04 obstacle detection sensors
│   │   └── motors.py           # L298N PWM motor control (forward, turn, rotate360)
│   ├── speech/
│   │   ├── __init__.py
│   │   ├── stt.py              # Vosk speech-to-text & wake-word listener
│   │   └── tts.py              # Piper neural text-to-speech engine
│   ├── ai/
│   │   ├── __init__.py
│   │   └── brain.py            # Ollama local LLM + OpenRouter fallback
│   └── ui/
│       ├── __init__.py
│       └── face.py             # Pygame animated kawaii face renderer
├── vosk_models/                # Offline Vosk speech recognition model (ignored in git)
├── piper_models/               # Offline Piper ONNX voice model (ignored in git)
├── .env                        # API keys (ignored in git)
├── .gitignore
└── README.md
```

## Hardware Wiring (Raspberry Pi)

### L298N Motor Driver
| L298N Pin | Function | Raspberry Pi BCM Pin |
| :--- | :--- | :--- |
| ENA | Left Motor PWM Speed | GPIO 18 |
| IN1 | Left Motor Forward | GPIO 23 |
| IN2 | Left Motor Backward | GPIO 24 |
| ENB | Right Motor PWM Speed | GPIO 13 |
| IN3 | Right Motor Forward | GPIO 27 |
| IN4 | Right Motor Backward | GPIO 22 |

### Dual HC-SR04 Ultrasonic Sensors
| Sensor | Pin | Raspberry Pi BCM Pin |
| :--- | :--- | :--- |
| Front-Left | TRIG | GPIO 17 |
| Front-Left | ECHO | GPIO 27 (use 1k/2k voltage divider) |
| Front-Right | TRIG | GPIO 5 |
| Front-Right | ECHO | GPIO 6 (use 1k/2k voltage divider) |

Note: In `saras/config.py`, `LEFT_SENSOR["ECHO"]` and `RIGHT_FWD` both default to `GPIO 27`. Move one of them to an unused GPIO pin on your Raspberry Pi to prevent pin contention.

## Setup & Installation

1. **Create and activate a virtual environment:**
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

2. **Install dependencies:**
   ```bash
   pip install pygame numpy scipy sounddevice vosk piper-tts requests python-dotenv gpiozero
   ```

3. **Download Speech Models:**
   - Place the Vosk model (`vosk-model-en-in-0.5`) inside `vosk_models/`.
   - Place the Piper voice model (`en_US-hfc_female-medium.onnx` and `.onnx.json`) inside `piper_models/`.
   - Update `MODEL_PATH` and `PIPER_MODEL` in `saras/config.py` if your paths differ.

4. **Configure Environment Variables:**
   Create a `.env` file in the project root:
   ```env
   OPENROUTER_API_KEY=your_openrouter_api_key_here
   ```

## Running the Robot

```bash
python3 main.py
```

- **Wake Words:** `"saras"`, `"hey saras"`, `"robot"`, `"hey robot"`, `"lingesan"`, `"groot"`
- **Voice Movement Commands:** `"move forward"`, `"go back"`, `"turn left"`, `"turn right"`, `"rotate 360"`, `"stop"`
- **Exit:** Say `"goodbye"` / `"exit"` or press `Q` / `ESC` in the display window.
