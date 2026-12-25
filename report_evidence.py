"""Small, validated game-only images for explicitly consented error reports."""
import base64
import io
import time
from PIL import Image

MAX_IMAGE = 131072

def image_bytes(photo):
    if not isinstance(photo, dict) or photo.get('mime') != 'image/jpeg':
        raise ValueError('올바른 오류 화면이 아닙니다.')
    encoded = photo.get('data', '')
    if not isinstance(encoded, str) or len(encoded) > 174764:
        raise ValueError('오류 화면이 너무 큽니다.')
    data = base64.b64decode(encoded, validate=True)
    if len(data) > MAX_IMAGE or not data.startswith(b'\xff\xd8\xff') or not data.endswith(b'\xff\xd9'):
        raise ValueError('올바른 오류 화면이 아닙니다.')
    with Image.open(io.BytesIO(data)) as image:
        if image.format != 'JPEG' or not (1 <= image.width <= 960 and 1 <= image.height <= 960):
            raise ValueError('오류 화면 크기를 확인할 수 없습니다.')
        if (image.width, image.height) != (photo.get('width'), photo.get('height')):
            raise ValueError('오류 화면 크기가 일치하지 않습니다.')
        image.load()
    return data

def screenshot(frame):
    # Input is the already captured, selected game client in OpenCV BGR order.
    image = Image.fromarray(frame[:, :, ::-1].copy()).convert('RGB')
    image.thumbnail((960, 960))
    for quality in (65, 50, 35):
        out = io.BytesIO(); image.save(out, format='JPEG', quality=quality)
        if len(out.getvalue()) <= MAX_IMAGE: break
    else: return None
    return dict(mime='image/jpeg', data=base64.b64encode(out.getvalue()).decode(),
                width=image.width, height=image.height, captured_at=str(int(time.time()*1000)), relation='error_frame')
