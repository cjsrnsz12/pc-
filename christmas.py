"""One-day 2026 event, evaluated in Korean time without changing user settings."""
from datetime import datetime, timedelta, timezone

KST = timezone(timedelta(hours=9))


def active(now=None):
    now = datetime.now(timezone.utc) if now is None else now
    if now.tzinfo is None:
        raise ValueError('시간대가 있는 시각이 필요합니다.')
    return now.astimezone(KST).date().isoformat() == '2026-12-25'
