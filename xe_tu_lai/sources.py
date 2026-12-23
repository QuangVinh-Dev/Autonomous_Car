"""Nguồn hình ảnh cho xe tự lái: camera, video file (tự lặp), và ảnh giả lập synthetic."""

from __future__ import annotations

import math
from pathlib import Path

import cv2
import numpy as np

import config


class SyntheticSource:
    """Sinh khung hình đường nhựa giả lập có vạch vàng thay đổi theo chu kỳ.

    Chu kỳ gồm 5 đoạn để kiểm thử đủ các trạng thái: 2 vạch thẳng, 2 vạch cua
    trái/phải, chỉ 1 vạch trái (né phải), chỉ 1 vạch phải (né trái), và mất vạch.
    """

    def __init__(self, width: int = config.FRAME_W, height: int = config.FRAME_H) -> None:
        self.width = width
        self.height = height
        self.index = 0

    def _draw_line(self, frame: np.ndarray, center_x: int) -> None:
        half_w = config.SYNTH_LINE_WIDTH // 2
        x1 = max(0, center_x - half_w)
        x2 = min(self.width - 1, center_x + half_w)
        y1 = int(self.height * config.ROI_START_RATIO)
        y2 = self.height - 1
        if x1 < x2:
            cv2.rectangle(frame, (x1, y1), (x2, y2), config.SYNTH_LINE_COLOR, -1)

    def read(self) -> tuple[bool, np.ndarray]:
        """Sinh khung hình BGR kế tiếp."""
        frame = np.full((self.height, self.width, 3), config.SYNTH_BG_COLOR, dtype=np.uint8)
        seg = config.SYNTH_SEGMENT_FRAMES
        phase = (self.index // seg) % 5
        local_t = (self.index % seg) / max(1, seg)
        mid = self.width // 2

        if phase == 0:
            # Hai vạch cân đối ở giữa
            self._draw_line(frame, mid - config.SYNTH_HALF_LANE)
            self._draw_line(frame, mid + config.SYNTH_HALF_LANE)
        elif phase == 1:
            # Hai vạch uốn cong lệch phải rồi lệch trái
            shift = int(config.SYNTH_SHIFT_AMP * math.sin(2.0 * math.pi * local_t))
            self._draw_line(frame, mid - config.SYNTH_HALF_LANE + shift)
            self._draw_line(frame, mid + config.SYNTH_HALF_LANE + shift)
        elif phase == 2:
            # Chỉ thấy một vạch bên trái -> né sang phải
            self._draw_line(frame, config.SYNTH_SINGLE_LEFT_X)
        elif phase == 3:
            # Chỉ thấy một vạch bên phải -> né sang trái
            self._draw_line(frame, config.SYNTH_SINGLE_RIGHT_X)
        else:
            # Mất vạch hoàn toàn
            pass

        self.index += 1
        return True, frame

    def release(self) -> None:
        """Không có tài nguyên ngoại vi cần giải phóng."""


class VideoFileSource:
    """Đọc video từ file và tự động quay lại đầu khi hết video."""

    def __init__(self, path: str) -> None:
        self.path = path
        self.cap = cv2.VideoCapture(path)
        if not self.cap.isOpened():
            raise RuntimeError(f"Khong mo duoc file video: {path}")

    def read(self) -> tuple[bool, np.ndarray | None]:
        """Đọc khung hình kế tiếp, tự lặp về khung đầu khi chạm cuối file."""
        ok, frame = self.cap.read()
        if not ok:
            self.cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
            ok, frame = self.cap.read()
        return ok, frame

    def release(self) -> None:
        """Giải phóng bộ giải mã video."""
        self.cap.release()


class CameraSource:
    """Đọc khung hình từ camera USB/CSI theo chỉ số thiết bị."""

    def __init__(self, index: int) -> None:
        self.cap = cv2.VideoCapture(index)
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, config.FRAME_W)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, config.FRAME_H)
        if not self.cap.isOpened():
            raise RuntimeError(f"Khong mo duoc camera chi so: {index}")

    def read(self) -> tuple[bool, np.ndarray | None]:
        """Đọc một khung hình từ camera."""
        return self.cap.read()

    def release(self) -> None:
        """Đóng thiết bị camera."""
        self.cap.release()


def open_source(src: str = config.SRC) -> SyntheticSource | VideoFileSource | CameraSource:
    """Mở nguồn hình dựa trên chuỗi SRC ("synthetic", chỉ số camera, hoặc đường dẫn video)."""
    text = str(src).strip()
    if text.lower() == "synthetic":
        return SyntheticSource()
    if text.isdigit():
        return CameraSource(int(text))
    if Path(text).exists():
        return VideoFileSource(text)
    raise FileNotFoundError(f"Khong tim thay nguon hinh: {text}")
