import base64
import zlib
import numpy as np


def _mask(encoded, width):
    bits = zlib.decompress(base64.b64decode(encoded))
    return np.unpackbits(np.frombuffer(bits, dtype=np.uint8)).reshape(-1, width).astype(bool)


_TITLE = _mask(b'eJyt0jFOwzAUBuA/yuDNvoBFOEaQLMyRImVpxRBvbJwJKUM3uIKjDl2NWDpEebxnFxIBC1KzOV/8/7Zj4HpPdECrEAGVxxaaB3VoyN1/tHSONR0ULTbDtPT/hZc+AE73lw4lDRY3Geqzf+5bH+cNNAJmFhjSXI1Pl6immZYhGCvQdRvwENBaOrouVgclYGb4IFECA0cJnLiD4THmDivg4wbeUykXMOELYKuUJuLlJungM8odJOXxVoBfMQwUV3jg3XIUzfYHQI4BAkeOEkDZeYeJKBTwPONthYpBw7ljjnr9BXcZFJ0MUUMC4D/IUfux3fHZfgN/VaAeeUb6A1ALrJehwBXv2yd7j9QE', 200)
_START = _mask(b'eJxjYCAVMEMIxgMMDGa3+f8f4GOW/4nBZmA4wMPM2AgT52FmbvyAYB8Esu1+8zAwwNnnQXrZP4LVA9lyzHyVUHMY5JhlJMFs+f8P5Jk5GGFsabBDIGqsm4EGg9hAMy0Pg9lg8wseg91p9xsohMyGup8CAADJw0Eu', 96)


def _matches(red, mask, x, y):
    h, w = mask.shape
    for dy in (0, -1, 1, -2, 2):
        for dx in (0, -1, 1, -2, 2):
            pixels = red[y+dy:y+dy+h, x+dx:x+dx+w] > 165
            if 2 * np.count_nonzero(pixels & mask) >= .82 * (pixels.sum() + mask.sum()):
                return True
    return False


def partner_ready(frame):
    """Verify title and enabled quick start on an 800x1000 BGR frame."""
    if frame.shape != (1000, 800, 3):
        return False
    for x in (220, 510):
        b, g, r = frame[940:970, x:x+70].mean(axis=(0, 1))
        if not (g > 125 and g > r + 75 and g > b + 15):
            return False
    red = frame[:, :, 2]
    return _matches(red, _TITLE, 18, 48) and _matches(red, _START, 354, 942)
