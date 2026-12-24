from datetime import datetime, timezone, timedelta
import pytest
from christmas import active


@pytest.mark.parametrize('moment,expected',[
    ('2026-12-24T14:59:59+00:00',False),
    ('2026-12-24T15:00:00+00:00',True),
    ('2026-12-25T14:59:59+00:00',True),
    ('2026-12-25T15:00:00+00:00',True),
    ('2026-12-31T14:59:59+00:00',True),
    ('2026-12-31T15:00:00+00:00',False),
    ('2027-12-25T00:00:00+09:00',False),
    ('2026-12-24T10:00:00-05:00',True),
])
def test_korean_holiday_window_boundaries(moment,expected):
    assert active(datetime.fromisoformat(moment)) is expected


def test_whole_theme_colors_restore_without_losing_semantic_colors():
    from christmas import COLORS,season_color
    assert len(COLORS)==len(set(COLORS.values()))
    assert not set(COLORS)&set(COLORS.values())
    for original,holiday in COLORS.items():
        assert season_color(original,True)==holiday
        assert season_color(holiday,True)==holiday
        assert season_color(holiday,False)==original
    assert season_color('#ff6547',True)=='#ff6547'
    assert season_color('SystemButtonFace',False)=='SystemButtonFace'
