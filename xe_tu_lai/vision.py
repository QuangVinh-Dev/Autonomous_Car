"""Module nhận diện vạch vàng thuần OpenCV/NumPy.

Hoàn toàn độc lập, không phụ thuộc thư viện GPIO hay phần cứng.
"""

from __future__ import annotations

import cv2
import numpy as np

import config


def make_mask(
    frame: np.ndarray,
    hsv_lower: tuple[int, int, int] = config.HSV_LOWER,
    hsv_upper: tuple[int, int, int] = config.HSV_UPPER,
    roi_start_ratio: float = config.ROI_START_RATIO,
    morph_kernel: int = config.MORPH_KERNEL,
    morph_iters: int = config.MORPH_ITERS,
) -> np.ndarray:
    """Cắt ROI nửa dưới khung hình, lọc màu vàng HSV và khử nhiễu hình thái học."""
    h = frame.shape[0]
    roi = frame[int(h * roi_start_ratio) :, :]
    hsv = cv2.cvtColor(roi, cv2.COLOR_BGR2HSV)
    lower = np.array(hsv_lower, dtype=np.uint8)
    upper = np.array(hsv_upper, dtype=np.uint8)
    mask = cv2.inRange(hsv, lower, upper)

    kernel = np.ones((morph_kernel, morph_kernel), dtype=np.uint8)
    mask = cv2.erode(mask, kernel, iterations=morph_iters)
    mask = cv2.dilate(mask, kernel, iterations=morph_iters)
    return mask


def find_lines(
    mask: np.ndarray,
    min_area: int = config.MIN_AREA,
    max_lines: int = config.MAX_LINES,
) -> list[float]:
    """Tìm tọa độ tâm x của tối đa max_lines vạch vàng lớn nhất, sắp xếp tăng theo x."""
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    # Lọc bỏ nhiễu nhỏ hơn MIN_AREA
    valid = []
    for contour in contours:
        area = cv2.contourArea(contour)
        if area >= min_area:
            valid.append((area, contour))

    # Giữ lại tối đa max_lines contour có diện tích lớn nhất
    valid.sort(key=lambda item: item[0], reverse=True)
    selected = valid[:max_lines]

    centers: list[float] = []
    for _, contour in selected:
        moments = cv2.moments(contour)
        if moments["m00"] > 0:
            centers.append(moments["m10"] / moments["m00"])

    # Sắp xếp từ trái sang phải theo tọa độ x
    centers.sort()
    return centers


def lane_error(
    lines: list[float],
    width: int = config.FRAME_W,
    safe_margin: int = config.SAFE_MARGIN,
) -> tuple[float | None, str]:
    """Tính sai số ngang so với tâm khung hình và nhãn trạng thái.

    - 2 vạch: sai số = trung điểm hai vạch - tâm khung hình.
    - 1 vạch: đặt mục tiêu cách vạch SAFE_MARGIN về phía đối diện.
    - 0 vạch: trả về (None, "mat vach").
    """
    center_x = width / 2.0

    if len(lines) >= 2:
        midpoint = (lines[0] + lines[1]) / 2.0
        return midpoint - center_x, config.STATUS_TWO_LINES

    if len(lines) == 1:
        line_x = lines[0]
        if line_x < center_x:
            # Vạch ở bên trái -> đặt mục tiêu sang phải
            target = line_x + safe_margin
            return target - center_x, config.STATUS_AVOID_RIGHT
        # Vạch ở bên phải -> đặt mục tiêu sang trái
        target = line_x - safe_margin
        return target - center_x, config.STATUS_AVOID_LEFT

    return None, config.STATUS_LOST


def process(frame: np.ndarray) -> tuple[float | None, str, np.ndarray]:
    """Xử lý một khung hình BGR và trả về (err, status, mask)."""
    mask = make_mask(frame)
    lines = find_lines(mask)
    err, status = lane_error(lines, width=frame.shape[1])
    return err, status, mask
