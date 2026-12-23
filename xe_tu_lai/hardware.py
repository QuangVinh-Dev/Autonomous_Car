"""Module giao tiếp phần cứng GPIO (servo lái & ESC ga) trên Raspberry Pi 5.

Đây là module DUY NHẤT được phép import lgpio.
Khi SIM=1 hoặc không có lgpio, lớp Car không chạm tới GPIO.
"""

from __future__ import annotations

import config


def clamp_pwm(value: int | float, low: int, high: int) -> int:
    """Kẹp giá trị PWM trong cả giới hạn tuyệt đối 1000-2000 us và [low, high]."""
    clamped = max(config.PWM_ABS_MIN, min(config.PWM_ABS_MAX, int(round(value))))
    return max(low, min(high, clamped))


class Car:
    """Điều khiển xung RC 50 Hz cho servo lái và ESC ga."""

    def __init__(
        self,
        sim: bool = config.SIM,
        gpio_chip: int = config.GPIO_CHIP,
        servo_pin: int = config.SERVO_PIN,
        esc_pin: int = config.ESC_PIN,
        pwm_freq: int = config.PWM_FREQ,
    ) -> None:
        self.sim = sim
        self.gpio_chip = gpio_chip
        self.servo_pin = servo_pin
        self.esc_pin = esc_pin
        self.pwm_freq = pwm_freq

        self._lgpio = None
        self._handle = None
        self._closed = False

        if not self.sim:
            try:
                import lgpio  # Chỉ import khi chạy thật trên Raspberry Pi

                self._lgpio = lgpio
                self._handle = lgpio.gpiochip_open(self.gpio_chip)
            except ImportError:
                print("[SIM] Khong tim thay thu vien lgpio, tu dong chuyen sang che do SIM.")
                self.sim = True

    def drive(self, servo_us: int | float, esc_us: int | float) -> tuple[int, int]:
        """Gửi xung PWM (đã kẹp an toàn) tới servo và ESC, trả về (servo_us, esc_us)."""
        safe_servo = clamp_pwm(servo_us, config.SERVO_MIN, config.SERVO_MAX)
        safe_esc = clamp_pwm(esc_us, config.ESC_MIN, config.ESC_MAX)

        if not self.sim and self._lgpio is not None and self._handle is not None:
            self._lgpio.tx_servo(self._handle, self.servo_pin, safe_servo, self.pwm_freq)
            self._lgpio.tx_servo(self._handle, self.esc_pin, safe_esc, self.pwm_freq)

        return safe_servo, safe_esc

    def stop(self) -> tuple[int, int]:
        """Dừng ga và đưa lái về vị trí giữa an toàn."""
        return self.drive(config.SERVO_CENTER, config.ESC_STOP)

    def close(self) -> None:
        """Dừng xe, ngắt xung PWM và đóng tài nguyên GPIO."""
        if self._closed:
            return
        self._closed = True

        self.stop()
        if not self.sim and self._lgpio is not None and self._handle is not None:
            self._lgpio.tx_servo(self._handle, self.servo_pin, 0, self.pwm_freq)
            self._lgpio.tx_servo(self._handle, self.esc_pin, 0, self.pwm_freq)
            self._lgpio.gpiochip_close(self._handle)
            self._handle = None

        print("Ngat xung an toan")
