from datetime import datetime, timezone, timedelta
import pytest
from christmas import active


@pytest.mark.parametrize('moment,expected',[
    ('2026-12-24T14:59:59+00:00',False),
    ('2026-12-24T15:00:00+00:00',True),
    ('2026-12-25T14:59:59+00:00',True),
    ('2026-12-25T15:00:00+00:00',False),
    ('2027-12-25T00:00:00+09:00',False),
    ('2026-12-24T10:00:00-05:00',True),
])
def test_korean_one_day_boundaries(moment,expected):
    assert active(datetime.fromisoformat(moment)) is expected
