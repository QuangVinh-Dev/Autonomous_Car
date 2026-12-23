"""Công cụ chỉnh ngưỡng màu vàng HSV bằng thanh trượt.

Bấm phím 'q' để thoát và in giá trị HSV_LOWER / HSV_UPPER ra terminal.
"""

from __future__ import annotations

import sys
from pathlib import Path

import cv2

# Cho phép import config, sources, vision khi chạy trực tiếp từ thư mục gốc hoặc tools/
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import config
from sources import open_source
import vision


def _noop(_value: int) -> None:
    """Hàm callback rỗng bắt buộc cho trackbar OpenCV."""


def main() -> None:
    """Mở cửa sổ thanh trượt HSV để dò ngưỡng vạch vàng thực tế."""
    if config.HEADLESS:
        print("Che do HEADLESS dang bat (thieu DISPLAY), khong the mo thanh truot OpenCV.")
        return

    source = open_source(config.SRC)
    win = config.TUNE_WINDOW_NAME
    cv2.namedWindow(win)

    lh, ls, lv = config.HSV_LOWER
    uh, us, uv = config.HSV_UPPER

    cv2.createTrackbar("H_min", win, lh, config.HSV_H_MAX, _noop)
    cv2.createTrackbar("S_min", win, ls, config.HSV_SV_MAX, _noop)
    cv2.createTrackbar("V_min", win, lv, config.HSV_SV_MAX, _noop)
    cv2.createTrackbar("H_max", win, uh, config.HSV_H_MAX, _noop)
    cv2.createTrackbar("S_max", win, us, config.HSV_SV_MAX, _noop)
    cv2.createTrackbar("V_max", win, uv, config.HSV_SV_MAX, _noop)

    lower = config.HSV_LOWER
    upper = config.HSV_UPPER

    try:
        while True:
            ok, frame = source.read()
            if not ok or frame is None:
                print("Khong doc duoc khung hinh.")
                break

            lower = (
                cv2.getTrackbarPos("H_min", win),
                cv2.getTrackbarPos("S_min", win),
                cv2.getTrackbarPos("V_min", win),
            )
            upper = (
                cv2.getTrackbarPos("H_max", win),
                cv2.getTrackbarPos("S_max", win),
                cv2.getTrackbarPos("V_max", win),
            )

            mask = vision.make_mask(frame, hsv_lower=lower, hsv_upper=upper)
            cv2.imshow(win, frame)
            cv2.imshow(config.TUNE_MASK_WINDOW_NAME, mask)

            if (cv2.waitKey(1) & 0xFF) == ord("q"):
                break
    finally:
        source.release()
        cv2.destroyAllWindows()
        print(f"HSV_LOWER = {lower}")
        print(f"HSV_UPPER = {upper}")


if __name__ == "__main__":
    main()
