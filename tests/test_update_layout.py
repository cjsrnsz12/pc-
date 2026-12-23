from types import SimpleNamespace
import pytest
from dialog_layout import flow_rows,keep_dialog_readable

@pytest.mark.parametrize('width',[300,472,552,652])
@pytest.mark.parametrize('scale',[1,1.5,2])
def test_action_rows_keep_whole_buttons_within_content(width,scale):
    widths=[round(n*scale) for n in (100,65,120,145,105)]
    positions=flow_rows(widths,width)
    cell=max(widths)
    assert len(positions)==len(widths)
    for row,column in positions:
        assert column<2
        assert column*(cell+8)+cell<=width
    assert positions==sorted(positions)


def test_readable_height_keeps_two_line_body_and_stays_on_work_area():
    updates=[]
    dialog=SimpleNamespace(_usable_height=960,_work_bottom=1030,_frame_height=40,
        winfo_screenheight=lambda:1080,minsize=lambda *args:updates.append(args) if args else (520,440),
        winfo_height=lambda:450,winfo_width=lambda:600,winfo_y=lambda:400,winfo_x=lambda:100,
        geometry=updates.append)
    keep_dialog_readable(dialog,740)
    assert updates==[(520,740),'600x740+100+250']
    updates.clear();keep_dialog_readable(dialog,1500)
    assert updates==[(520,960),'600x960+100+30']
