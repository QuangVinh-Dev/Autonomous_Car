"""Bộ điều khiển PD + làm mượt sai số + nhớ hướng lái khi mất vạch.

Hoàn toàn độc lập, không phụ thuộc thư viện GPIO hay phần cứng.
"""

from __future__ import annotations

import config


def _clamp(value: float, low: float, high: float) -> float:
    """Kẹp giá trị trong khoảng [low, high]."""
    return max(low, min(high, value))


class LaneController:
    """Tính lệnh lái servo và ga ESC từ sai số vạch đường."""

    def __init__(
        self,
        kp: float = config.KP,
        kd: float = config.KD,
        smooth: float = config.SMOOTH,
        lost_max: int = config.LOST_MAX,
        servo_center: int = config.SERVO_CENTER,
        servo_min: int = config.SERVO_MIN,
        servo_max: int = config.SERVO_MAX,
        esc_slow: int = config.ESC_SLOW,
        esc_cruise: int = config.ESC_CRUISE,
        throttle_err_max: float = config.THROTTLE_ERR_MAX,
        steer_sign: int = config.STEER_SIGN,
    ) -> None:
        self.kp = kp
        self.kd = kd
        self.smooth = smooth
        self.lost_max = lost_max
        self.servo_center = servo_center
        self.servo_min = servo_min
        self.servo_max = servo_max
        self.esc_slow = esc_slow
        self.esc_cruise = esc_cruise
        self.throttle_err_max = throttle_err_max
        self.steer_sign = steer_sign

        self.smooth_err: float = 0.0
        self.prev_err: float = 0.0
        self.lost_count: int = 0
        self.last_servo: int = servo_center

    def reset(self) -> None:
        """Đưa trạng thái bộ điều khiển về ban đầu."""
        self.smooth_err = 0.0
        self.prev_err = 0.0
        self.lost_count = 0
        self.last_servo = self.servo_center

    def update(self, err: float | None) -> tuple[int, int]:
        """Nhận sai số (px hoặc None khi mất vạch), trả về (servo_us, esc_us)."""
        if err is None:
            self.lost_count += 1
            if self.lost_count <= self.lost_max:
                # Giữ hướng lái cũ trong tối đa LOST_MAX khung hình
                servo = self.last_servo
            else:
                # Quá LOST_MAX khung thì trả lái về giữa
                servo = self.servo_center
                self.smooth_err = 0.0
                self.prev_err = 0.0
                self.last_servo = self.servo_center
            servo_out = int(_clamp(servo, self.servo_min, self.servo_max))
            return servo_out, int(self.esc_slow)

        # Thấy lại vạch -> reset bộ đếm mất vạch
        self.lost_count = 0

        # Làm mượt sai số theo bộ lọc thông thấp
        self.smooth_err = self.smooth * err + (1.0 - self.smooth) * self.smooth_err
        deriv = self.smooth_err - self.prev_err
        self.prev_err = self.smooth_err

        # Bộ điều khiển PD cho góc lái
        delta = self.steer_sign * (self.kp * self.smooth_err + self.kd * deriv)
        servo_out = int(round(_clamp(self.servo_center + delta, self.servo_min, self.servo_max)))
        self.last_servo = servo_out

        # Giảm ga tuyến tính theo |sai số|, luôn nằm trong [ESC_SLOW, ESC_CRUISE]
        ratio = min(1.0, abs(self.smooth_err) / self.throttle_err_max)
        esc_raw = self.esc_cruise - ratio * (self.esc_cruise - self.esc_slow)
        esc_out = int(round(_clamp(esc_raw, self.esc_slow, self.esc_cruise)))

        return servo_out, esc_out
