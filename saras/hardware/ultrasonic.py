"""
Dual HC-SR04 Ultrasonic Sensor controller with background monitoring.
"""

import threading
import time
from saras.config import ULTRASONIC_CONFIG
from saras.hardware import MOTOR_TYPE, GPIO


class UltrasonicSensors:
    def __init__(self):
        self.motor_type = MOTOR_TYPE
        self.left_distance = 999.0
        self.right_distance = 999.0
        self.monitoring = False
        self.lock = threading.Lock()

        if self.motor_type == "GPIOZERO":
            self._init_gpiozero()
        elif self.motor_type == "GPIO":
            self._init_gpio()
        else:
            print("Ultrasonic sensors disabled - simulation mode")

    def _init_gpiozero(self):
        try:
            from gpiozero import DistanceSensor
            cfg = ULTRASONIC_CONFIG
            self.left_sensor = DistanceSensor(
                echo=cfg["LEFT_SENSOR"]["ECHO"],
                trigger=cfg["LEFT_SENSOR"]["TRIG"],
                max_distance=4.0,
            )
            self.right_sensor = DistanceSensor(
                echo=cfg["RIGHT_SENSOR"]["ECHO"],
                trigger=cfg["RIGHT_SENSOR"]["TRIG"],
                max_distance=4.0,
            )
            print("Ultrasonic sensors initialized (gpiozero)")
        except Exception as e:
            print(f"Sensor init failed: {e}")
            self.motor_type = None

    def _init_gpio(self):
        try:
            cfg = ULTRASONIC_CONFIG
            GPIO.setmode(GPIO.BCM)
            GPIO.setup(cfg["LEFT_SENSOR"]["TRIG"], GPIO.OUT)
            GPIO.setup(cfg["RIGHT_SENSOR"]["TRIG"], GPIO.OUT)
            GPIO.setup(cfg["LEFT_SENSOR"]["ECHO"], GPIO.IN)
            GPIO.setup(cfg["RIGHT_SENSOR"]["ECHO"], GPIO.IN)
            GPIO.output(cfg["LEFT_SENSOR"]["TRIG"], GPIO.LOW)
            GPIO.output(cfg["RIGHT_SENSOR"]["TRIG"], GPIO.LOW)
            time.sleep(0.1)
            print("Ultrasonic sensors initialized (GPIO)")
        except Exception as e:
            print(f"Sensor init failed: {e}")
            self.motor_type = None

    def _measure_distance_gpio(self, trig_pin, echo_pin):
        try:
            GPIO.output(trig_pin, GPIO.HIGH)
            time.sleep(0.00001)
            GPIO.output(trig_pin, GPIO.LOW)
            timeout = time.time() + 0.1
            pulse_start = time.time()
            while GPIO.input(echo_pin) == GPIO.LOW:
                pulse_start = time.time()
                if pulse_start > timeout:
                    return 999.0
            timeout = time.time() + 0.1
            pulse_end = time.time()
            while GPIO.input(echo_pin) == GPIO.HIGH:
                pulse_end = time.time()
                if pulse_end > timeout:
                    return 999.0
            pulse_duration = pulse_end - pulse_start
            return round(pulse_duration * 17150, 2)
        except Exception:
            return 999.0

    def get_distances(self):
        with self.lock:
            return self.left_distance, self.right_distance

    def update_distances(self):
        if self.motor_type == "GPIOZERO":
            try:
                self.left_distance = self.left_sensor.distance * 100
                self.right_distance = self.right_sensor.distance * 100
            except Exception:
                self.left_distance = 999.0
                self.right_distance = 999.0
        elif self.motor_type == "GPIO":
            cfg = ULTRASONIC_CONFIG
            self.left_distance = self._measure_distance_gpio(
                cfg["LEFT_SENSOR"]["TRIG"], cfg["LEFT_SENSOR"]["ECHO"]
            )
            time.sleep(0.06)
            self.right_distance = self._measure_distance_gpio(
                cfg["RIGHT_SENSOR"]["TRIG"], cfg["RIGHT_SENSOR"]["ECHO"]
            )
        else:
            self.left_distance = 999.0
            self.right_distance = 999.0

    def start_monitoring(self):
        if self.monitoring:
            return
        self.monitoring = True
        self.monitor_thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self.monitor_thread.start()
        print("Ultrasonic monitoring started")

    def _monitor_loop(self):
        while self.monitoring:
            with self.lock:
                self.update_distances()
            time.sleep(0.2)

    def stop_monitoring(self):
        self.monitoring = False

    def check_obstacle(self):
        left, right = self.get_distances()
        cfg = ULTRASONIC_CONFIG
        danger = cfg["OBSTACLE_DISTANCE_CM"]
        warning = cfg["WARNING_DISTANCE_CM"]
        if left < danger or right < danger:
            return "danger_left" if left < right else "danger_right"
        if left < warning or right < warning:
            return "warning_left" if left < right else "warning_right"
        return "clear"

    def cleanup(self):
        self.stop_monitoring()
        if self.motor_type == "GPIOZERO":
            try:
                self.left_sensor.close()
                self.right_sensor.close()
            except Exception:
                pass
