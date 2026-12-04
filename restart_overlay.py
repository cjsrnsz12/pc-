"""Recognize and mask the game's long-session restart notice."""
import base64
from functools import lru_cache

import cv2
import numpy as np


_SAMPLE = (
    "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"
    "kVHgQWvv/wDI1MnWNAD5VAAAAABJRU5ErkJggg=="
)

@lru_cache(maxsize=1)
def templates():
    sample = cv2.imdecode(np.frombuffer(base64.b64decode(_SAMPLE), np.uint8), cv2.IMREAD_GRAYSCALE)
    return [cv2.resize(sample, None, fx=scale, fy=scale) for scale in (.65, .75, .85, .95, 1, 1.05, 1.15, 1.25, 1.35)]


def mask_restart_notice(frame):
    gray = cv2.cvtColor(cv2.resize(frame, (400, 500)), cv2.COLOR_BGR2GRAY)
    best_score, bounds = .86, None
    for template in templates():
        _, score, _, (x, y) = cv2.minMaxLoc(cv2.matchTemplate(gray, template, cv2.TM_CCOEFF_NORMED))
        if score <= best_score:
            continue
        h, w = template.shape
        button = frame[2*y+int(1.2*h):2*y+int(1.6*h), 2*x+w//2:2*x+3*w//2]
        blue, green, red = cv2.split(button)
        if np.mean((green > 110) & (green > red.astype(float)*1.4) & (green > blue.astype(float)*1.2)) < .45:
            continue
        best_score = score
        bounds = (max(0, 2*x-4), max(0, 2*y-4), min(800, 2*(x+w)+4), min(1000, 2*(y+h)+4))
    if bounds is None:
        return frame, None
    x1, y1, x2, y2 = bounds
    masked = frame.copy()
    masked[y1:y2, x1:x2] = 0
    return masked, bounds


def covers(bounds, point):
    if bounds is None:
        return False
    x1, y1, x2, y2 = bounds
    x, y = point
    return x1 <= x < x2 and y1 <= y < y2
