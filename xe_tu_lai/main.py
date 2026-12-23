"""Vòng lặp chính điều khiển xe tự lái dò vạch."""

from __future__ import annotations

import os
import time

import cv2

import config
from control import LaneController
from hardware import Car
from sources import open_source
import vision


def _status_to_line_count(status: str) -> int:
    """Quy đổi nhãn trạng thái sang số vạch nhận diện được (0, 1 hoặc 2)."""
    if status == config.STATUS_TWO_LINES:
        return 2
    if status == config.STATUS_LOST:
        return 0
    return 1


def _print_summary(total: int, counts: dict[int, int]) -> None:
    """In thống kê tỷ lệ khung hình nhận diện 0/1/2 vạch."""
    if total == 0:
        print("Tong ket: 0 khung hinh.")
        return
    print(f"Tong ket ({total} khung hinh):")
    for num in (0, 1, 2):
        ratio = 100.0 * counts[num] / total
        print(f"  {num} vach: {counts[num]} ({ratio:.1f}%)")


def run() -> None:
    """Khởi động nguồn hình, bộ điều khiển, phần cứng và chạy vòng lặp an toàn."""
    car = Car(sim=config.SIM)
    controller = LaneController()
    source = None

    total_frames = 0
    read_fails = 0
    last_status = None
    counts = {0: 0, 1: 0, 2: 0}
    start_time = time.monotonic()

    print(
        f"Khoi dong: SIM={int(car.sim)} SRC={config.SRC} "
        f"HEADLESS={int(config.HEADLESS)} MAX_SECONDS={config.MAX_SECONDS}"
    )

    try:
        source = open_source(config.SRC)

        while True:
            # Kiểm tra dừng khẩn bằng file STOP
            if os.path.exists(config.STOP_FILE):
                servo_us, esc_us = car.stop()
                prefix = "[SIM] " if car.sim else ""
                print(
                    f"{prefix}Phat hien file {config.STOP_FILE} -> dung khan "
                    f"servo={servo_us} esc={esc_us}"
                )
                break

            # Kiểm tra giới hạn thời gian chạy (nếu MAX_SECONDS > 0)
            elapsed = time.monotonic() - start_time
            if config.MAX_SECONDS > 0 and elapsed >= config.MAX_SECONDS:
                print(f"Het thoi gian MAX_SECONDS={config.MAX_SECONDS}s -> thoat.")
                break

            ok, frame = source.read()
            if not ok or frame is None:
                read_fails += 1
                print(f"Canh bao: doc khung hinh that bai ({read_fails}/{config.MAX_READ_FAILS})")
                if read_fails > config.MAX_READ_FAILS:
                    servo_us, esc_us = car.stop()
                    print(
                        f"Mat nguon hinh qua {config.MAX_READ_FAILS} khung lien tiep "
                        f"-> dung xe servo={servo_us} esc={esc_us}"
                    )
                    break
                continue

            read_fails = 0
            total_frames += 1

            err, status, mask = vision.process(frame)
            counts[_status_to_line_count(status)] += 1

            servo_us, esc_us = controller.update(err)
            servo_us, esc_us = car.drive(servo_us, esc_us)

            # In log khi đổi trạng thái hoặc theo chu kỳ LOG_EVERY_N
            if status != last_status or total_frames % config.LOG_EVERY_N == 0:
                err_text = "None" if err is None else f"{err:+.1f}"
                prefix = "[SIM] " if car.sim else ""
                print(
                    f"{prefix}f={total_frames:04d} status={status:<8s} "
                    f"err={err_text:>6s} servo={servo_us} esc={esc_us}"
                )
                last_status = status

            if not config.HEADLESS:
                debug_frame = frame.copy()
                err_text = "None" if err is None else f"{err:+.1f}"
                cv2.putText(
                    debug_frame,
                    f"{status} | err={err_text} | S={servo_us} E={esc_us}",
                    (10, 30),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    config.OVERLAY_FONT_SCALE,
                    config.OVERLAY_TEXT_COLOR,
                    config.OVERLAY_THICKNESS,
                )
                cv2.imshow(config.OVERLAY_WINDOW_NAME, debug_frame)
                cv2.imshow(config.TUNE_MASK_WINDOW_NAME, mask)
                if (cv2.waitKey(1) & 0xFF) == ord("q"):
                    print("Nguoi dung bam 'q' -> thoat.")
                    break

            if config.LOOP_DELAY > 0 and (car.sim or config.SRC.lower() == "synthetic"):
                time.sleep(config.LOOP_DELAY)

    except KeyboardInterrupt:
        print("\nNhan Ctrl+C -> dung an toan.")
    finally:
        car.stop()
        car.close()
        if source is not None:
            source.release()
        if not config.HEADLESS:
            cv2.destroyAllWindows()
        _print_summary(total_frames, counts)


if __name__ == "__main__":
    run()
