#!/usr/bin/env python3
"""
Saras - Kawaii AI Robot (Modular Entry Point)
"""

import threading
import time
import signal
import pygame

from saras.config import WIDTH, HEIGHT, FPS, WAKE_WORDS
from saras.core.state import RobotState
from saras.core.controller import ai_loop
from saras.hardware.ultrasonic import UltrasonicSensors
from saras.hardware.motors import MotorController
from saras.speech.stt import SpeechRecognizer
from saras.speech.tts import TextToSpeech
from saras.ai.brain import RobotBrain
from saras.ui.face import SimpleKawaiiFace


def main():
    print("\nStarting Saras Kawaii Robot (Modular)")
    print("=" * 50)

    state = RobotState()
    stop_event = threading.Event()

    stt = SpeechRecognizer(state, stop_event)
    if not stt.init_vosk():
        print("Vosk model not initialized. Exiting.")
        return

    tts = TextToSpeech(state, stop_event)
    tts.init_piper()

    brain = RobotBrain(state)
    ultrasonic = UltrasonicSensors()
    motors = MotorController()

    try:
        ultrasonic.start_monitoring()
    except Exception as e:
        print("Ultrasonic start error:", e)

    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Kawaii AI Robot")
    clock = pygame.time.Clock()
    face = SimpleKawaiiFace(screen, WIDTH, HEIGHT, state)

    worker = threading.Thread(
        target=ai_loop,
        args=(state, stop_event, stt, tts, brain, motors, ultrasonic),
        daemon=True,
    )
    worker.start()

    def _handle_sig(sig, frame):
        print("Signal received, shutting down...")
        stop_event.set()

    signal.signal(signal.SIGINT, _handle_sig)
    signal.signal(signal.SIGTERM, _handle_sig)

    last = time.time()
    running = True

    print("\nRobot ready. Say the wake word to interact.")
    print("  Wake words:", ", ".join(WAKE_WORDS))
    print("  Movement commands: forward/back/left/right/rotate360/stop")
    print("  Press Q or ESC to quit\n")

    try:
        while running and not stop_event.is_set():
            now = time.time()
            dt = now - last
            last = now

            for ev in pygame.event.get():
                if ev.type == pygame.QUIT:
                    running = False
                if ev.type == pygame.KEYDOWN and ev.key in (pygame.K_q, pygame.K_ESCAPE):
                    running = False

            face.update(dt)
            face.draw()

            # Draw ultrasonic warnings overlay
            obstacle_state = ultrasonic.check_obstacle()
            font = pygame.font.SysFont(None, 24)
            if obstacle_state.startswith("danger"):
                txt = "DANGER: Obstacle very close!"
                color = (255, 100, 100)
            elif obstacle_state.startswith("warning"):
                txt = "Warning: Obstacle nearby"
                color = (255, 200, 0)
            else:
                txt = "Path Clear"
                color = (100, 255, 100)

            img = font.render(txt, True, (0, 0, 0))
            pygame.draw.rect(
                screen,
                color,
                (10, 10, img.get_width() + 20, img.get_height() + 12),
                border_radius=8,
            )
            screen.blit(img, (20, 14))

            pygame.display.flip()
            clock.tick(FPS)

    except Exception as e:
        print("Main loop error:", e)
    finally:
        print("\nCleaning up...")
        stop_event.set()
        worker.join(timeout=1.0)
        try:
            ultrasonic.cleanup()
        except Exception:
            pass
        try:
            motors.cleanup()
        except Exception:
            pass
        pygame.quit()
        print("Goodbye!")


if __name__ == "__main__":
    main()
