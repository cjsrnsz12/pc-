"""Recognize and mask the game's long-session restart notice."""
import base64
from functools import lru_cache

import cv2
import numpy as np


_SAMPLE = (
    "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"
    "kVHgQWvv/wDI1MnWNAD5VAAAAABJRU5ErkJggg=="
)

# Restart dialog as rendered over the Abyss entry settings.
_ENTRY_SAMPLE = (
    "iVBORw0KGgoAAAANSUhEUgAAAL4AAABJCAAAAACmiMPgAAASvElEQVR42s1beZhVxZX/nVN1731LrzTNquyrigIiKuCKmKgoGaPG"
    "ZeIWRSchZJvkG3WSmMQY8+XLSCJGFP1idjIxxgUnE3WMgrTiFgMiiIBha0CB3t52762qM3+81yvd0IYmsb6vu1+/d6vqV6fO+Z1T"
    "59SjCUQMEMHo/pNn2H7DqjWKjXDYjQQkQhCAAAFIwJBe9hZQ6afUTMO2faruL/uMRyKACOgYEIEQJ2bMmfTmzvqX32+fu5tX6NWn"
    "BADsEHCskTNeEBkhdkIB58SvjPNCrd2k9NsjZ9r+hUAA0tYCJK1vkoBqTxkydPLaZ+pCDwIR0LEggsSnXeeeXL43yz4dBB6LtL9H"
    "RfG0jtx1YaQcEsZz+RhUxZmISJBKZXJAUBHnhUAggogAIJ8C2ChOF8I0C0ee0VGOVVU2h0Sq2VQwEGf88uaIJLbp/nPn8sMrfBa4"
    "Inyb+PyMH/2hJWCiAzC3vdBMfuzEBgCiIBRO5q2nwoDFRYGLu66WGJIQ5GKC6GpqiUGpZK4FBBdUmDwAYibrBAAlGRBXqMgVUslI"
    "R9roQqGK2SHrKvfH5YwgakhUNoYEiLiw/F++sOqeUEGEiWBTi0fO+0WcUm3oqRt1Ic8T7ZFYRRaK/CQSCWZYSxrM0rWnQIiQjwkg"
    "2ygVCZVO5TPEBAqbOUHFJRafdnlhtjlBIpF3sYUIgEIuk8vFgEhLU1PcwR5UKv7FvFGLAyMCBsRf1HLFniR3p9eddMgYA5bQmVBA"
    "USGOCgCZ0HS1OOdADGFfciGBCOSaJVWeyGeZCQIKW9gDxNnYARARX2dzCS1F5RcmgFyeAi+KCIEWEHcyd07uuSLzY18AJsQ3uutC"
    "r1ur7MIDiuGEmQgUqIADLdoHlGvvSa0LYAVFuRBOwATtcuyZbEnYIoWsYkCcc06KoLWGgPJ5QOBrAJJOxVylgbQPYW2kEzYvvE5u"
    "DAlMZtp5C3K6B/QdhM+OFDliZo8goZK8VTARlO4ifmIWZ0AgYiJxjslP+xCVLCNARISYRATiXEkwYV6rTEyxCJPjfAwI+WFzhhSk"
    "KSQkJewiU51bcP60iFjUjUu3+D3xdscdI1OIrcA3CAAnRVELJ405oJsiG4uTdIKIxFqYwM83ujQJnBMhChLWQQBxIiIQzydKVJYx"
    "oCBcGk+Ks1srQTofd/UW/pal85XjeHL1bxKlnaeDeCsRJiIS1lHe0yBDKTYAAhcesFoRZnEBkPaFiAQJEmON0744ISY/aSIpkSYg"
    "IqTDfD4fKkJgmUxRAbXySABQuirKHIgq8ZuaKUa7jz2zN9WR8Fo/thbKkfMRi1bG+VFIPkIl+cgJxXEEZ63mWFhgs86QxzFAQtAx"
    "HFhQiChVbgo+vJTbTxznWhJJ1yLiM+ciJVBFOlEMiTT5sdMgE7FvwgSIbEP/cjRmyyOj02GztCJr3wPe+/THV+uaKTf63aIfPsFs"
    "HdFS83LT7JpVO6bUrEjNyNSpj2/YjDFVb9po4pjnjy0jQDZvVWbIyUnsX1WYlYqjZA4bJiXgoDZsnT76L9tmuZVIlE9buy513pat"
    "Z5y4vLaxYvXUlKV3B5ptkwgQ++4uqNOGrt56/OAVucwxtS94bsSoVwqF0RNXTknF8t60dWv3OQDk8q7zFni/X1qjB2TruTtlsWO+"
    "ePTis9df9KlPX7bz+ivOnVz3X6PKH/7p137wjrt03GckOuH6utvKsiQj7lvkj3wwasCwd7905rjxz43dVPajJa+FINx/6ue3zb9m"
    "zrCVLuvfcscb6QW/PvnmxNT0C2d/ZmFNk77vY4UHF3oCNeym7fy5T2296sqps5dHx9xXecuKxvPOWmGjif/xylcqsua71/z2jSKv"
    "mOYuCFV9doCe81pDsjv4wYuvPkSxc6mLFj1ad1IcTZh60Yzrf2scwCQBkYF+6Hc+HggQn+XNa3bHPX7Cnv46Glr7uiATQkDzfnX/"
    "U6e1HD17RfMF/a7buNm4FedX/umcU3yjH344sHPjTdfYyKt6hJC64KGfr5wem+ELTnh6x4L5y4QIcA7e0t96iuOeIjre/+q5elC9"
    "655qYkcX1byNwvqLRsjGSZRq3rO36D3E8W1TEjmhK88mN/Yl8O6quXtkWuGDzzb92I8yXPiJnlP2uK8zEyZWNA7uP+m1iV/55sDv"
    "fT4XnhY8enlhf4XFuHMSGyxc84iTHs8KOHz5svFu7dE0aGzdJvP4tP4iICIB4qyfdFe986rXA5u4wTrcyQdqPgGQskHra0Dm+wsn"
    "37XP7GBS7ZHBM6+eeCI9UEWgVW8G/OzSq9K2+Zvvtoyq3Ld9d2LamaLjGWj4wTfuee6P019bnMq9VNa48WKvsGbevOfHvVWGTced"
    "YH9qABn75aehCPTDqycu3Ku2BPurZ0EC1R4YMgOFsEfx76zWiQ2qw3o6SD+co2/9iYKZOXPvtTf2f8Hp2JSMRLL/U1BTj/kEW2Ic"
    "tzGf//6Se9+826VulWk3LDVlzw2d8QF43bIRTz7VEBayofUKp1szaFzVulUzhuljVzZ+6bxPf67h3LyxYVyQ93LEezfPee22UfMr"
    "vrZrO/HcRwaiYGIHIM5bxb97JWlVt/DVOyfpit2qAx+VCEqAePKtS/YFxKaq5RsSzh+wRS2cUJ9RYhxG38ANSbXzUTvlku8V8gVz"
    "2gg7Ibkr/Xr96V9IXP2rPw/5yqItXPmfK0b961vD6DUVxC2ja3fCvrP79IVLGuLx1z4z9sSJFzckMsdPHV1+Zfi8z276V8tu+QRd"
    "9kxNdYa51pejb0BOAeq0tPceeMK/3/e27hb+7kqdLHTvaSn98we8PZk90lR9J6R6Rf1t1+a/EzdEUGtHn0U71zRuXxfGZ/6uWfmY"
    "OtO+x5eoPbPnPPTEvKvHPVg3JwN/4+aainsB+euz4nJeuRNvwKqNZ4ZS+Ypc6K+bsze7f+SF8ZrZQKHOm7vyqdt/uXHe67sGlhFa"
    "ws0bzkD29X2ubvg5lG7IDZr12Fvda0+YpLqbd6puTdc6pRLwMyogwMWFOLDWq8hHJWIKWkSqq7daAlRx05ymjDJpLiSG+TA7mlMB"
    "AbBZcFkipXLGRsn+jGhHzAAhKXkSkJA4YReX5+NA0gqAK8QA4CeaBQCXFaJkwXUIHDsgHLqkZ/gA4EonLAEYAoKj1qOnMOCc7jSk"
    "MCAg5wBw69GMAQEn2WmbswJRJCUlldYoVUCOSCBCxUGKdijFP+Q6HD86w79f9xiilaYGUakTtb5RXJgjB4JYUmSYrQBQpWMqCbM4"
    "JrHawRE5RXlOFmLLEJGiLNg5YRZbOrQwQJ2np+L6ip91PPx3CjxxyEC/21amLZWR2q5GNr/vj93fMKQfqLDVEFUKfC9o3p8Kml1l"
    "v+1p5VRhUGbX0dOfqnXp/WHSCZHNBsmmGj/RtNcfnkTDLv67kxq6twmPzg5DfWvmnp9d8bfEV+86Obxj1dKvl9+6DVK7/mtRxc+O"
    "2r+ZUs8uvuTSa1om3vXJW05RLd+a/8z/zb8kdcZ7s24/7uZ8WYHW3zzzs5feMKLmkT8tmpIj/5eLpLf4pRv1QMd4uZdt8aJqTik+"
    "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"
)

@lru_cache(maxsize=1)
def templates():
    sample = cv2.imdecode(np.frombuffer(base64.b64decode(_SAMPLE), np.uint8), cv2.IMREAD_GRAYSCALE)
    entry = cv2.imdecode(np.frombuffer(base64.b64decode(_ENTRY_SAMPLE), np.uint8), cv2.IMREAD_GRAYSCALE)
    return [cv2.resize(sample, None, fx=scale, fy=scale) for scale in (.65, .75, .85, .95, 1, 1.05, 1.125, 1.15, 1.25, 1.35)] + [entry]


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


def blocks_entry_settings(bounds, difficulty_box, together_box):
    if bounds is None:
        return False
    left, top, right, bottom = bounds
    return any(
        left < x2 and right > x1 and top < y2 and bottom > y1
        for x1, y1, x2, y2 in (difficulty_box, together_box)
    )
