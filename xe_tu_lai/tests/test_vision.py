"""Kiểm thử module vision.py bằng ảnh tổng hợp (numpy + cv2.rectangle)."""

from __future__ import annotations

import cv2
import numpy as np

import config
from control import LaneController
import vision


def _blank_frame() -> np.ndarray:
    """Tạo ảnh đường tối 640x480 không có vạch."""
    return np.full((config.FRAME_H, config.FRAME_W, 3), config.SYNTH_BG_COLOR, dtype=np.uint8)


def _draw_yellow_rect(
    frame: np.ndarray,
    center_x: int,
    width: int = config.SYNTH_LINE_WIDTH,
    y1: int | None = None,
    y2: int | None = None,
) -> None:
    """Vẽ một vạch vàng hình chữ nhật lên khung hình."""
    if y1 is None:
        y1 = int(config.FRAME_H * config.ROI_START_RATIO) + 10
    if y2 is None:
        y2 = config.FRAME_H - 10
    x1 = max(0, center_x - width // 2)
    x2 = min(config.FRAME_W - 1, center_x + width // 2)
    cv2.rectangle(frame, (x1, y1), (x2, y2), config.SYNTH_LINE_COLOR, -1)


def test_two_symmetric_lines_error_near_zero() -> None:
    """Hai vạch cân đối quanh tâm -> sai số xấp xỉ 0 và trạng thái '2 vach'."""
    frame = _blank_frame()
    mid = config.FRAME_W // 2
    _draw_yellow_rect(frame, mid - 140)
    _draw_yellow_rect(frame, mid + 140)

    err, status, mask = vision.process(frame)

    assert err is not None
    assert abs(err) < 2.0
    assert status == config.STATUS_TWO_LINES
    assert mask.shape[0] == int(config.FRAME_H * (1.0 - config.ROI_START_RATIO))


def test_two_lines_shifted_right_and_left() -> None:
    """Hai vạch lệch phải -> sai số > 0; lệch trái -> sai số < 0."""
    mid = config.FRAME_W // 2

    frame_right = _blank_frame()
    _draw_yellow_rect(frame_right, mid - 140 + 60)
    _draw_yellow_rect(frame_right, mid + 140 + 60)
    err_right, status_right, _ = vision.process(frame_right)

    assert err_right is not None and err_right > 0
    assert status_right == config.STATUS_TWO_LINES

    frame_left = _blank_frame()
    _draw_yellow_rect(frame_left, mid - 140 - 60)
    _draw_yellow_rect(frame_left, mid + 140 - 60)
    err_left, status_left, _ = vision.process(frame_left)

    assert err_left is not None and err_left < 0
    assert status_left == config.STATUS_TWO_LINES


def test_single_left_line_steers_right() -> None:
    """Một vạch bên trái (trong khoảng SAFE_MARGIN) -> err > 0 và lái sang phải."""
    frame = _blank_frame()
    line_x = config.FRAME_W // 2 - 100
    _draw_yellow_rect(frame, line_x)

    err, status, _ = vision.process(frame)
    controller = LaneController()
    servo_us, _ = controller.update(err)

    assert err is not None and err > 0
    assert "ne" in status
    assert servo_us > config.SERVO_CENTER


def test_single_right_line_steers_left() -> None:
    """Một vạch bên phải (trong khoảng SAFE_MARGIN) -> err < 0 và lái sang trái."""
    frame = _blank_frame()
    line_x = config.FRAME_W // 2 + 100
    _draw_yellow_rect(frame, line_x)

    err, status, _ = vision.process(frame)
    controller = LaneController()
    servo_us, _ = controller.update(err)

    assert err is not None and err < 0
    assert "ne" in status
    assert servo_us < config.SERVO_CENTER


def test_single_line_safe_margin_geometry() -> None:
    """Kiểm tra đúng công thức mục tiêu cách vạch SAFE_MARGIN về phía đối diện."""
    width = config.FRAME_W
    center = width / 2.0

    err_left, _ = vision.lane_error([200.0], width=width, safe_margin=config.SAFE_MARGIN)
    assert err_left == (200.0 + config.SAFE_MARGIN) - center

    err_far_left, _ = vision.lane_error([100.0], width=width, safe_margin=config.SAFE_MARGIN)
    assert err_far_left == (100.0 + config.SAFE_MARGIN) - center

    err_right, _ = vision.lane_error([440.0], width=width, safe_margin=config.SAFE_MARGIN)
    assert err_right == (440.0 - config.SAFE_MARGIN) - center


def test_no_line_returns_none() -> None:
    """Không có vạch vàng -> err là None và trạng thái 'mat vach'."""
    frame = _blank_frame()
    err, status, _ = vision.process(frame)

    assert err is None
    assert status == config.STATUS_LOST


def test_small_yellow_noise_ignored() -> None:
    """Vết vàng nhỏ hơn MIN_AREA phải bị lọc bỏ."""
    frame = _blank_frame()
    # Hình vuông 15x15 = 225 px < MIN_AREA (400)
    cv2.rectangle(frame, (300, 320), (315, 335), config.SYNTH_LINE_COLOR, -1)

    err, status, _ = vision.process(frame)

    assert err is None
    assert status == config.STATUS_LOST


def test_top_half_ignored_by_roi() -> None:
    """Vạch vàng nằm ở nửa trên khung hình không được nhận diện."""
    frame = _blank_frame()
    _draw_yellow_rect(frame, config.FRAME_W // 2, y1=20, y2=180)

    err, status, _ = vision.process(frame)

    assert err is None
    assert status == config.STATUS_LOST


def test_find_lines_keeps_two_largest_sorted() -> None:
    """Khi có 3 vạch, chỉ giữ 2 vạch lớn nhất và sắp xếp tăng theo x."""
    frame = _blank_frame()
    _draw_yellow_rect(frame, 520, width=32)  # lớn (bên phải)
    _draw_yellow_rect(frame, 320, width=14, y1=350, y2=410)  # nhỏ hơn nhưng >= MIN_AREA
    _draw_yellow_rect(frame, 120, width=36)  # lớn nhất (bên trái)

    mask = vision.make_mask(frame)
    lines = vision.find_lines(mask)

    assert len(lines) == 2
    assert lines[0] < lines[1]
    assert abs(lines[0] - 120) < 5
    assert abs(lines[1] - 520) < 5
