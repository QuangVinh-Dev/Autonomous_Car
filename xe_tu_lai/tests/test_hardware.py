"""Kiểm thử hardware.py ở chế độ SIM, nguồn synthetic và tách phụ thuộc lgpio."""

from __future__ import annotations

from pathlib import Path

import config
from hardware import Car, clamp_pwm
from sources import SyntheticSource
import vision


def test_clamp_pwm_absolute_and_device_limits() -> None:
    """clamp_pwm luôn kẹp trong cả [1000, 2000] và giới hạn riêng của thiết bị."""
    assert clamp_pwm(500, config.SERVO_MIN, config.SERVO_MAX) == config.SERVO_MIN
    assert clamp_pwm(2500, config.SERVO_MIN, config.SERVO_MAX) == config.SERVO_MAX
    assert clamp_pwm(1050, config.SERVO_MIN, config.SERVO_MAX) == config.SERVO_MIN
    assert clamp_pwm(1950, config.SERVO_MIN, config.SERVO_MAX) == config.SERVO_MAX
    assert clamp_pwm(1500, config.SERVO_MIN, config.SERVO_MAX) == 1500

    # Kẹp tuyệt đối 1000-2000 kể cả khi giới hạn truyền vào rộng hơn
    assert clamp_pwm(800, 500, 2500) == config.PWM_ABS_MIN
    assert clamp_pwm(2300, 500, 2500) == config.PWM_ABS_MAX


def test_car_sim_drive_stop_close(capsys) -> None:
    """Ở chế độ SIM, Car trả về giá trị đã kẹp, stop về center/stop và close in an toàn."""
    car = Car(sim=True)
    servo, esc = car.drive(2200, 1700)
    assert servo == config.SERVO_MAX
    assert esc == config.ESC_MAX

    servo, esc = car.drive(900, 1200)
    assert servo == config.SERVO_MIN
    assert esc == config.ESC_MIN

    stop_servo, stop_esc = car.stop()
    assert stop_servo == config.SERVO_CENTER
    assert stop_esc == config.ESC_STOP

    car.close()
    captured = capsys.readouterr()
    assert "Ngat xung an toan" in captured.out


def test_synthetic_source_contains_all_statuses() -> None:
    """Nguồn synthetic phải sinh đủ 3 nhóm trạng thái: '2 vach', 'ne', 'mat vach'."""
    src = SyntheticSource()
    seen = set()
    total_cycle = config.SYNTH_SEGMENT_FRAMES * 5
    for _ in range(total_cycle):
        ok, frame = src.read()
        assert ok
        _, status, _ = vision.process(frame)
        seen.add(status)

    assert config.STATUS_TWO_LINES in seen
    assert any("ne" in s for s in seen)
    assert config.STATUS_LOST in seen


def test_no_lgpio_import_outside_hardware() -> None:
    """vision.py và control.py tuyệt đối không import lgpio."""
    root = Path(__file__).resolve().parent.parent
    for filename in ("vision.py", "control.py"):
        content = (root / filename).read_text(encoding="utf-8")
        assert "import lgpio" not in content
        assert "from lgpio" not in content
