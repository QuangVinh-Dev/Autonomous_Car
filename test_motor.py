"""Thu cho banh lan: khong camera, khong vach vang.
Chay: python3 test_motor.py            (xe that, BANH PHAI NANG KHOI DAT)
      SIM=1 python3 test_motor.py      (khong phat xung, chi in)
Tham so: THROTTLE=1560 SECONDS=5 python3 test_motor.py
Dung khan: gat cong tac nguon, Ctrl+C, hoac 'touch STOP' o terminal khac.
"""
import os
import time

SIM = os.environ.get("SIM", "0") == "1"
SERVO_PIN, ESC_PIN, FREQ = 18, 13, 50
SERVO_CENTER, ESC_STOP = 1500, 1500
THROTTLE = int(os.environ.get("THROTTLE", "1560"))  # ga thu
SECONDS = float(os.environ.get("SECONDS", "5"))     # thoi gian chay
MAX_THROTTLE = 1600                                  # tran an toan
STEP, STEP_DELAY = 5, 0.1                            # tang ga tu tu

try:
    import lgpio
except ImportError:
    lgpio = None
if not SIM and lgpio is None:
    raise SystemExit("Khong co lgpio. Dung SIM=1 hoac cai python3-lgpio.")
if not (ESC_STOP < THROTTLE <= MAX_THROTTLE):
    raise SystemExit(f"THROTTLE phai trong ({ESC_STOP}, {MAX_THROTTLE}]")

h = None if SIM else lgpio.gpiochip_open(4)


def pulse(pin, us):
    us = int(max(1000, min(2000, us)))
    if h is not None:
        lgpio.tx_pwm(h, pin, FREQ, us / 20000.0 * 100.0)
    return us


try:
    print("Khoi dong: lai giua, ga dung. Cho ESC 3 giay...")
    pulse(SERVO_PIN, SERVO_CENTER)
    pulse(ESC_PIN, ESC_STOP)
    time.sleep(3 if not SIM else 0.1)

    print(f"Tang ga tu tu len {THROTTLE}, giu {SECONDS}s")
    us = ESC_STOP
    while us < THROTTLE:
        if os.path.exists("STOP"):
            raise KeyboardInterrupt
        us = min(THROTTLE, us + STEP)
        pulse(ESC_PIN, us)
        print(f"  ga={us}")
        time.sleep(STEP_DELAY)

    t0 = time.time()
    while time.time() - t0 < SECONDS:
        if os.path.exists("STOP"):
            print("Gap file STOP -> dung.")
            break
        time.sleep(0.05)
except KeyboardInterrupt:
    print("Bi ngat -> dung.")
finally:
    print("Dung ga, lai ve giua, ngat xung.")
    pulse(ESC_PIN, ESC_STOP)
    pulse(SERVO_PIN, SERVO_CENTER)
    time.sleep(0.5 if not SIM else 0)
    if h is not None:
        lgpio.tx_pwm(h, SERVO_PIN, 0, 0)
        lgpio.tx_pwm(h, ESC_PIN, 0, 0)
        lgpio.gpiochip_close(h)
