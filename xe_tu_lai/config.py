"""Tập trung toàn bộ tham số cấu hình cho xe tự lái dò vạch.

Đọc các biến môi trường: SIM, SRC, HEADLESS, MAX_SECONDS.
Không đặt hằng số phần cứng/thuật toán rải rác ở các module khác.
"""

from __future__ import annotations

import os
import sys


def _parse_bool(value: str) -> bool:
    """Chuyển chuỗi biến môi trường sang bool."""
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _detect_headless() -> bool:
    """Tự bật headless nếu biến HEADLESS được đặt hoặc Linux thiếu DISPLAY."""
    env_val = os.getenv("HEADLESS")
    if env_val is not None and env_val.strip() != "":
        return _parse_bool(env_val)
    return sys.platform.startswith("linux") and not os.environ.get("DISPLAY")


# --- Chế độ chạy (đọc từ biến môi trường) ---
SIM: bool = _parse_bool(os.getenv("SIM", "0"))
SRC: str = os.getenv("SRC", "synthetic" if SIM else "0")
HEADLESS: bool = _detect_headless()
MAX_SECONDS: float = float(os.getenv("MAX_SECONDS", "0"))

# --- Khung hình & vòng lặp ---
FRAME_W: int = 640
FRAME_H: int = 480
LOOP_DELAY: float = 0.03  # Giây nghỉ giữa hai khung khi chạy mô phỏng
LOG_EVERY_N: int = 10  # In trạng thái định kỳ mỗi N khung hình

# --- Phần cứng Raspberry Pi 5 / PWM RC ---
GPIO_CHIP: int = 4
SERVO_PIN: int = 18
ESC_PIN: int = 13
PWM_FREQ: int = 50  # Tần số RC 50 Hz

PWM_ABS_MIN: int = 1000
PWM_ABS_MAX: int = 2000

SERVO_CENTER: int = 1500
SERVO_MIN: int = 1150  # Trái tối đa
SERVO_MAX: int = 1850  # Phải tối đa

ESC_STOP: int = 1500  # Dừng
ESC_SLOW: int = 1530  # Thấp nhất khi vào cua
ESC_CRUISE: int = 1555  # Chạy chậm bình thường
ESC_MIN: int = ESC_STOP
ESC_MAX: int = ESC_CRUISE

# --- An toàn ---
STOP_FILE: str = "STOP"
MAX_READ_FAILS: int = 10  # Mất nguồn hình quá 10 khung liên tiếp thì dừng xe

# --- Thị giác máy tính (ROI, HSV, hình thái học, lọc contour) ---
ROI_START_RATIO: float = 0.5  # Nửa dưới khung hình
HSV_LOWER: tuple[int, int, int] = (15, 80, 80)
HSV_UPPER: tuple[int, int, int] = (35, 255, 255)
MORPH_KERNEL: int = 5
MORPH_ITERS: int = 1
MIN_AREA: int = 400
MAX_LINES: int = 2
SAFE_MARGIN: int = 140  # Khoảng cách mục tiêu khi chỉ thấy 1 vạch (px)

# Nhãn trạng thái nhận diện
STATUS_TWO_LINES: str = "2 vach"
STATUS_AVOID_RIGHT: str = "ne phai"
STATUS_AVOID_LEFT: str = "ne trai"
STATUS_LOST: str = "mat vach"

# --- Bộ điều khiển PD ---
SMOOTH: float = 0.5  # Hệ số làm mượt sai số (0..1)
KP: float = 1.4
KD: float = 0.6
STEER_SIGN: int = 1  # Đổi thành -1 nếu servo thật quay ngược chiều
LOST_MAX: int = 15  # Số khung giữ hướng lái cũ khi mất vạch
THROTTLE_ERR_MAX: float = 160.0  # |sai số| để giảm ga về ESC_SLOW (px)

# --- Tham số nguồn ảnh giả lập (synthetic) ---
SYNTH_BG_COLOR: tuple[int, int, int] = (45, 45, 45)
SYNTH_LINE_COLOR: tuple[int, int, int] = (0, 220, 255)  # BGR màu vàng
SYNTH_LINE_WIDTH: int = 28
SYNTH_HALF_LANE: int = 140
SYNTH_SHIFT_AMP: int = 75
SYNTH_SINGLE_LEFT_X: int = 215
SYNTH_SINGLE_RIGHT_X: int = 425
SYNTH_SEGMENT_FRAMES: int = 40

# --- Giới hạn thanh trượt & hiển thị ---
HSV_H_MAX: int = 179
HSV_SV_MAX: int = 255
OVERLAY_FONT_SCALE: float = 0.6
OVERLAY_THICKNESS: int = 2
OVERLAY_TEXT_COLOR: tuple[int, int, int] = (0, 255, 0)
OVERLAY_WINDOW_NAME: str = "Xe tu lai - Debug"
TUNE_WINDOW_NAME: str = "Chinh HSV"
TUNE_MASK_WINDOW_NAME: str = "Mask vang"
