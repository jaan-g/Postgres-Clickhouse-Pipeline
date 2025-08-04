from etl.transform import get_watermark
from datetime import datetime

class DummyCH:
    def execute(self, q): return [(None,)]

def test_get_watermark_defaults_to_epoch():
    w = get_watermark(DummyCH(), 'impressions')
    assert isinstance(w, datetime)
    assert w == datetime(1970, 1, 1)
