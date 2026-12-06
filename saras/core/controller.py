"""
Movement command detection, execution, and main voice-to-action AI loop.
"""

import threading
import time
from saras.config import (
    MOVEMENT_KEYWORDS,
    FORWARD_DURATION,
    BACKWARD_DURATION,
    ROTATE360_DURATION,
)


def detect_movement_command(text):
    """Detect if text contains movement commands."""
    if not text:
        return None
    text = text.lower()
    for action, keywords in MOVEMENT_KEYWORDS.items():
        for keyword in keywords:
            if keyword in text:
                return action
    return None


def execute_movement(command, state, motors, ultrasonic, tts):
    """Execute movement command in a non-blocking thread with ultrasonic safety checks."""
    if motors.moving:
        print("Canceling previous movement")
        motors.stop()
        time.sleep(0.2)

    def _run():
        try:
            state.set_emotion("excited")
            start_time = time.time()
            if command == "forward":
                if ultrasonic.check_obstacle().startswith("danger"):
                    print("Danger detected - refusing forward")
                    tts.speak("Obstacle too close. I will not move forward.")
                    return
                state.set_status("Moving forward")
                motors.move_forward(duration=FORWARD_DURATION)
                print(f"Forward done in {time.time() - start_time:.2f}s")
            elif command == "backward":
                state.set_status("Moving backward")
                motors.move_backward(duration=BACKWARD_DURATION)
            elif command == "left":
                if ultrasonic.check_obstacle().startswith("danger"):
                    tts.speak("There's an obstacle - cannot turn safely.")
                    return
                state.set_status("Turning left")
                motors.turn_left(duration=0.8)
            elif command == "right":
                if ultrasonic.check_obstacle().startswith("danger"):
                    tts.speak("There's an obstacle - cannot turn safely.")
                    return
                state.set_status("Turning right")
                motors.turn_right(duration=0.8)
            elif command == "rotate360":
                if ultrasonic.check_obstacle().startswith("danger"):
                    tts.speak("Obstacle too close - cannot rotate.")
                    return
                state.set_status("Rotating")
                motors.rotate360(duration=ROTATE360_DURATION)
            elif command == "stop":
                state.set_status("Stopping")
                motors.stop()

            state.set_status("Ready")
            state.set_emotion("happy")
        except Exception as e:
            print("Movement execution error:", e)
            state.set_status("Movement error")

    t = threading.Thread(target=_run, daemon=True)
    motors.movement_thread = t
    t.start()


def ai_loop(state, stop_event, stt, tts, brain, motors, ultrasonic):
    """Background worker loop: Wake Word -> Listen -> Movement or AI Response."""
    while not stop_event.is_set():
        try:
            woke = stt.listen_for_wake_word()
            if not woke or stop_event.is_set():
                continue

            state.set_emotion("excited")
            state.set_status("How can I help?")
            time.sleep(0.4)

            text = stt.listen_once()
            if not text:
                state.set_status("Didn't catch that...")
                time.sleep(0.6)
                continue

            txt_low = text.lower().strip()
            if txt_low in ["exit", "quit", "goodbye", "bye"]:
                tts.speak("Goodbye! See you later!")
                stop_event.set()
                break

            movement_cmd = detect_movement_command(text)
            if movement_cmd:
                print(f"Movement command recognized: {movement_cmd}")
                if movement_cmd in ("forward", "left", "right", "rotate360") and ultrasonic.check_obstacle().startswith("danger"):
                    tts.speak("Obstacle detected nearby. I won't move.")
                    continue
                tts.speak(f"Okay, {movement_cmd}")
                execute_movement(movement_cmd, state, motors, ultrasonic, tts)
                continue

            reply = brain.ask(text)
            cleaned = brain.clean_text(reply)
            tts_thread = threading.Thread(target=tts.speak, args=(cleaned,), daemon=True)
            tts_thread.start()

        except Exception as e:
            print("AI thread error:", e)
            time.sleep(0.5)
