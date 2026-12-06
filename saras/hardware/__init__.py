"""Hardware abstraction layer for Raspberry Pi GPIO, motors, and ultrasonic sensors."""

GPIO = None
try:
    from gpiozero import DistanceSensor
    MOTOR_TYPE = "GPIOZERO"
    print("gpiozero available (initial preference)")
except Exception:
    try:
        import RPi.GPIO as GPIO
        MOTOR_TYPE = "GPIO"
        print("RPi.GPIO available")
    except Exception:
        MOTOR_TYPE = None
        print("No motor control library found - running in simulation mode")
