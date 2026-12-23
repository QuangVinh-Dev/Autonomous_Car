"""Kiểm thử bộ điều khiển PD, giữ hướng khi mất vạch và giới hạn an toàn PWM."""

from __future__ import annotations

import config
from control import LaneController


def test_lost_line_holds_direction_for_lost_max_then_centers() -> None:
    """Mất vạch giữ nguyên góc lái cuối đúng LOST_MAX khung, khung tiếp theo về giữa."""
    ctrl = LaneController()
    held_servo, _ = ctrl.update(80.0)
    assert held_servo != config.SERVO_CENTER

    # Đúng LOST_MAX khung đầu mất vạch -> giữ nguyên held_servo
    for i in range(config.LOST_MAX):
        servo, esc = ctrl.update(None)
        assert servo == held_servo, f"Sai o khung mat vach thu {i + 1}"
        assert esc >= config.ESC_SLOW

    # Khung LOST_MAX + 1 -> trả lái về giữa
    servo_after, esc_after = ctrl.update(None)
    assert servo_after == config.SERVO_CENTER
    assert esc_after >= config.ESC_SLOW


def test_lost_counter_resets_when_line_returns() -> None:
    """Thấy lại vạch trước LOST_MAX khung thì bộ đếm mất vạch reset."""
    ctrl = LaneController()
    ctrl.update(-60.0)
    for _ in range(config.LOST_MAX - 2):
        ctrl.update(None)

    # Thấy lại vạch
    servo_back, _ = ctrl.update(-60.0)
    assert servo_back < config.SERVO_CENTER

    # Lại mất vạch -> phải giữ được đủ LOST_MAX khung nữa
    for _ in range(config.LOST_MAX):
        servo_hold, _ = ctrl.update(None)
        assert servo_hold == servo_back

    servo_center, _ = ctrl.update(None)
    assert servo_center == config.SERVO_CENTER


def test_servo_and_throttle_stay_within_bounds() -> None:
    """Với mọi sai số cực đoan, servo luôn trong [SERVO_MIN, SERVO_MAX] và ga >= ESC_SLOW."""
    ctrl = LaneController()
    errors = [-10000.0, -500.0, -200.0, -50.0, 0.0, 50.0, 200.0, 500.0, 10000.0, None]

    for err in errors:
        servo, esc = ctrl.update(err)
        assert config.SERVO_MIN <= servo <= config.SERVO_MAX
        assert config.ESC_SLOW <= esc <= config.ESC_CRUISE


def test_throttle_decreases_with_larger_error() -> None:
    """Sai số lớn khi vào cua phải giảm ga so với khi đi thẳng."""
    ctrl_straight = LaneController()
    _, esc_straight = ctrl_straight.update(0.0)

    ctrl_turn = LaneController()
    _, esc_turn = ctrl_turn.update(200.0)

    assert esc_straight == config.ESC_CRUISE
    assert esc_turn < esc_straight
    assert esc_turn >= config.ESC_SLOW
