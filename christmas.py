"""2026 Christmas event through December31, evaluated in Korean time without changing user settings."""
from datetime import date, datetime, timedelta, timezone

KST = timezone(timedelta(hours=9))

# Bijective values allow widgets opened during the event to restore exactly too.
COLORS = {
    '#0c1220':'#28151e','#162136':'#173b2e','#263550':'#633541',
    '#111c30':'#341e28','#101929':'#20131b','#455577':'#b99966',
    '#2d405b':'#887044','#536780':'#c79e62','#34425a':'#65513e',
    '#51dfb0':'#8bc794','#7cecc8':'#b0dfad','#05271e':'#102d20',
    '#edf2ff':'#fff2d8','#9caccc':'#cbbf9f','#cad5ed':'#eed8a5',
    '#b8d2d5':'#e6d7bc','#172239':'#39232a','#30435f':'#824654',
    '#354b6e':'#925361','#182237':'#3d2a31','#30425e':'#754b51',
    '#365c56':'#346342','#23483e':'#274b34','#314660':'#876a47',
    '#5e8aa8':'#cbab70','#426381':'#b28b56','#354e73':'#86535a',
    '#8190aa':'#b5aa92','#b9cbea':'#e8d9b6','#293c58':'#70404d',
    '#b7a5ff':'#ffe2a0','#9cebd7':'#d1e4ae','#53657c':'#9e865d',
    '#62718d':'#c5a97b','#426d8b':'#bf9b54','#ffffff':'#fff7e7',
    '#000000':'#3a2029','#dcdad5':'#dfcfb1',
}
_NORMAL = {value:key for key,value in COLORS.items()}


def season_color(value, day=None):
    value=str(value)
    named={'white':'#ffffff','black':'#000000'}
    key=named.get(value.lower(),value.lower())
    if key not in _NORMAL and key not in COLORS and key not in ("#ffffff","#000000"):
        return value
    normal=_NORMAL.get(key,key)
    return COLORS.get(normal,normal) if (active() if day is None else day) else normal


def active(now=None):
    now = datetime.now(timezone.utc) if now is None else now
    if now.tzinfo is None:
        raise ValueError('시간대가 있는 시각이 필요합니다.')
    return date(2026,12,25) <= now.astimezone(KST).date() <= date(2026,12,31)
