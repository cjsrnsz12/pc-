import cv2
import numpy as np

from recognition_timing import UltimateTiming
from vision import Vision


def test_ultimate_uses_fixed_ten_seconds_and_pauses_without_hud():
    timer = UltimateTiming()
    assert not timer.ready(0, active=True, can_click=True)
    assert not timer.ready(4, active=True, can_click=True)
    assert not timer.ready(100, active=False, can_click=True)
    assert not timer.ready(200, active=True, can_click=True)
    assert not timer.ready(205, active=True, can_click=True)
    assert not timer.ready(206, active=True, can_click=False)
    assert timer.ready(206, active=True, can_click=True)
    timer.clicked()
    assert not timer.ready(215, active=True, can_click=True)
    assert timer.ready(216, active=True, can_click=True)
    timer.reset()
    assert not timer.ready(300, active=True, can_click=True)
    assert timer.ready(310, active=True, can_click=True)


def test_ultimate_requires_the_hud_and_slot_six(monkeypatch):
    detector = Vision.__new__(Vision)
    detector.frame = np.zeros((1000, 800, 3), dtype=np.uint8)
    detector.gray = cv2.cvtColor(detector.frame, cv2.COLOR_BGR2GRAY)
    badge = detector.skill_badge_templates()[-1][1]
    height, width = badge.shape
    detector.gray[840:840+height, 551:551+width] = badge
    assert detector.ultimate_target() is None
    monkeypatch.setattr(detector, 'combat_hud', lambda _: True)
    assert detector.ultimate_target() == (583, 871)
    detector.gray.fill(0)
    assert detector.ultimate_target() is None
