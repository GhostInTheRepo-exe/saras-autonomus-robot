"""
L298N PWM Motor Controller supporting gpiozero, RPi.GPIO, and simulation fallback.
"""

import threading
import time
from saras.config import (
    MOTOR_CONFIG,
    FORWARD_DURATION,
    BACKWARD_DURATION,
    TURN_DURATION,
    ROTATE360_DURATION,
)
from saras.hardware import MOTOR_TYPE, GPIO


class MotorController:
    def __init__(self):
        self.motor_type = MOTOR_TYPE
        self.lock = threading.Lock()
        self.moving = False
        self.stop_requested = False
        self.movement_thread = None

        self.enable_left = None
        self.enable_right = None
        self.motor_left_fwd = None
        self.motor_left_bwd = None
        self.motor_right_fwd = None
        self.motor_right_bwd = None

        self.pwm_left = None
        self.pwm_right = None

        if self.motor_type == "GPIOZERO":
            self._init_gpiozero()
        elif self.motor_type == "GPIO":
            self._init_gpio()
        else:
            print("Motor control disabled - running in simulation mode")

    def _init_gpiozero(self):
        try:
            from gpiozero import PWMOutputDevice, DigitalOutputDevice
            cfg = MOTOR_CONFIG["GPIOZERO"]
            self.enable_left = PWMOutputDevice(cfg["ENABLE_LEFT"])
            self.enable_right = PWMOutputDevice(cfg["ENABLE_RIGHT"])
            self.motor_left_fwd = DigitalOutputDevice(cfg["LEFT_FWD"])
            self.motor_left_bwd = DigitalOutputDevice(cfg["LEFT_BWD"])
            self.motor_right_fwd = DigitalOutputDevice(cfg["RIGHT_FWD"])
            self.motor_right_bwd = DigitalOutputDevice(cfg["RIGHT_BWD"])
            self.enable_left.value = 0.7
            self.enable_right.value = 0.7
            print("gpiozero with L298N initialized")
        except Exception as e:
            print(f"gpiozero init failed: {e}")
            self.motor_type = None

    def _init_gpio(self):
        try:
            GPIO.setmode(GPIO.BCM)
            GPIO.setwarnings(False)
            pins = MOTOR_CONFIG["GPIO"]
            for pin in [
                pins["LEFT_MOTOR_FWD"],
                pins["LEFT_MOTOR_BWD"],
                pins["RIGHT_MOTOR_FWD"],
                pins["RIGHT_MOTOR_BWD"],
            ]:
                GPIO.setup(pin, GPIO.OUT)
                GPIO.output(pin, GPIO.LOW)
            GPIO.setup(pins["ENABLE_LEFT"], GPIO.OUT)
            GPIO.setup(pins["ENABLE_RIGHT"], GPIO.OUT)
            self.pwm_left = GPIO.PWM(pins["ENABLE_LEFT"], 1000)
            self.pwm_right = GPIO.PWM(pins["ENABLE_RIGHT"], 1000)
            self.pwm_left.start(0)
            self.pwm_right.start(0)
            print("GPIO motors initialized")
        except Exception as e:
            print(f"GPIO init failed: {e}")
            self.motor_type = None

    def _gpio_drive(self, lf, lb, rf, rb):
        pins = MOTOR_CONFIG["GPIO"]
        try:
            GPIO.output(pins["LEFT_MOTOR_FWD"], GPIO.HIGH if lf else GPIO.LOW)
            GPIO.output(pins["LEFT_MOTOR_BWD"], GPIO.HIGH if lb else GPIO.LOW)
            GPIO.output(pins["RIGHT_MOTOR_FWD"], GPIO.HIGH if rf else GPIO.LOW)
            GPIO.output(pins["RIGHT_MOTOR_BWD"], GPIO.HIGH if rb else GPIO.LOW)
        except Exception as e:
            print("GPIO drive error:", e)

    def _wait_interruptible(self, duration, step=0.1):
        elapsed = 0.0
        while elapsed < duration:
            if self.stop_requested:
                break
            time.sleep(step)
            elapsed += step

    def move_forward(self, duration=FORWARD_DURATION, speed=70):
        print(f"move_forward: duration={duration}s speed={speed}%")
        with self.lock:
            self.moving = True
            self.stop_requested = False
        start = time.time()
        try:
            if self.motor_type == "GPIOZERO":
                self.motor_left_fwd.on()
                self.motor_left_bwd.off()
                self.motor_right_fwd.on()
                self.motor_right_bwd.off()
                sv = speed / 100.0
                self.enable_left.value = sv
                self.enable_right.value = sv
                self._wait_interruptible(duration)
                self.stop()
            elif self.motor_type == "GPIO":
                self._gpio_drive(1, 0, 1, 0)
                self.pwm_left.ChangeDutyCycle(speed)
                self.pwm_right.ChangeDutyCycle(speed)
                self._wait_interruptible(duration)
                self.stop()
            else:
                self._wait_interruptible(duration)
        finally:
            print(f"move_forward actual {time.time() - start:.2f}s")
            with self.lock:
                self.moving = False

    def move_backward(self, duration=BACKWARD_DURATION, speed=70):
        print(f"move_backward: duration={duration}s speed={speed}%")
        with self.lock:
            self.moving = True
            self.stop_requested = False
        start = time.time()
        try:
            if self.motor_type == "GPIOZERO":
                self.motor_left_fwd.off()
                self.motor_left_bwd.on()
                self.motor_right_fwd.off()
                self.motor_right_bwd.on()
                sv = speed / 100.0
                self.enable_left.value = sv
                self.enable_right.value = sv
                self._wait_interruptible(duration)
                self.stop()
            elif self.motor_type == "GPIO":
                self._gpio_drive(0, 1, 0, 1)
                self.pwm_left.ChangeDutyCycle(speed)
                self.pwm_right.ChangeDutyCycle(speed)
                self._wait_interruptible(duration)
                self.stop()
            else:
                self._wait_interruptible(duration)
        finally:
            print(f"move_backward actual {time.time() - start:.2f}s")
            with self.lock:
                self.moving = False

    def turn_left(self, duration=TURN_DURATION, speed=60):
        print(f"turn_left: {duration}s")
        with self.lock:
            self.moving = True
            self.stop_requested = False
        try:
            if self.motor_type == "GPIOZERO":
                self.motor_left_fwd.off()
                self.motor_left_bwd.on()
                self.motor_right_fwd.on()
                self.motor_right_bwd.off()
                sv = speed / 100.0
                self.enable_left.value = sv
                self.enable_right.value = sv
                self._wait_interruptible(duration, step=0.05)
                self.stop()
            elif self.motor_type == "GPIO":
                self._gpio_drive(0, 1, 1, 0)
                self.pwm_left.ChangeDutyCycle(speed)
                self.pwm_right.ChangeDutyCycle(speed)
                time.sleep(duration)
                self.stop()
            else:
                time.sleep(duration)
        finally:
            with self.lock:
                self.moving = False

    def turn_right(self, duration=TURN_DURATION, speed=60):
        print(f"turn_right: {duration}s")
        with self.lock:
            self.moving = True
            self.stop_requested = False
        try:
            if self.motor_type == "GPIOZERO":
                self.motor_left_fwd.on()
                self.motor_left_bwd.off()
                self.motor_right_fwd.off()
                self.motor_right_bwd.on()
                sv = speed / 100.0
                self.enable_left.value = sv
                self.enable_right.value = sv
                self._wait_interruptible(duration, step=0.05)
                self.stop()
            elif self.motor_type == "GPIO":
                self._gpio_drive(1, 0, 0, 1)
                self.pwm_left.ChangeDutyCycle(speed)
                self.pwm_right.ChangeDutyCycle(speed)
                time.sleep(duration)
                self.stop()
            else:
                time.sleep(duration)
        finally:
            with self.lock:
                self.moving = False

    def rotate360(self, duration=ROTATE360_DURATION, speed=80):
        print(f"rotate360: duration={duration}s")
        with self.lock:
            self.moving = True
            self.stop_requested = False
        try:
            if self.motor_type == "GPIOZERO":
                self.motor_left_fwd.on()
                self.motor_left_bwd.off()
                self.motor_right_fwd.off()
                self.motor_right_bwd.on()
                sv = speed / 100.0
                self.enable_left.value = sv
                self.enable_right.value = sv
                self._wait_interruptible(duration, step=0.05)
                self.stop()
            elif self.motor_type == "GPIO":
                self._gpio_drive(1, 0, 0, 1)
                self.pwm_left.ChangeDutyCycle(speed)
                self.pwm_right.ChangeDutyCycle(speed)
                time.sleep(duration)
                self.stop()
            else:
                self._wait_interruptible(duration, step=0.05)
        finally:
            with self.lock:
                self.moving = False

    def stop(self):
        print("Stopping motors")
        try:
            if self.motor_type == "GPIOZERO":
                try:
                    self.motor_left_fwd.off()
                    self.motor_left_bwd.off()
                    self.motor_right_fwd.off()
                    self.motor_right_bwd.off()
                    self.enable_left.value = 0.0
                    self.enable_right.value = 0.0
                except Exception:
                    pass
            elif self.motor_type == "GPIO":
                pins = MOTOR_CONFIG["GPIO"]
                GPIO.output(pins["LEFT_MOTOR_FWD"], GPIO.LOW)
                GPIO.output(pins["LEFT_MOTOR_BWD"], GPIO.LOW)
                GPIO.output(pins["RIGHT_MOTOR_FWD"], GPIO.LOW)
                GPIO.output(pins["RIGHT_MOTOR_BWD"], GPIO.LOW)
                if self.pwm_left:
                    self.pwm_left.ChangeDutyCycle(0)
                if self.pwm_right:
                    self.pwm_right.ChangeDutyCycle(0)
        except Exception as e:
            print("Stop error:", e)
        with self.lock:
            self.stop_requested = True
            self.moving = False

    def cleanup(self):
        self.stop()
        if self.motor_type == "GPIO":
            try:
                if self.pwm_left:
                    self.pwm_left.stop()
                if self.pwm_right:
                    self.pwm_right.stop()
                GPIO.cleanup()
            except Exception:
                pass
