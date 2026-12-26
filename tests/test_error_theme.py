import pytest
from error_theme import error_palette


def contrast(a,b):
    def luminance(color):
        parts=[int(color[i:i+2],16)/255 for i in (1,3,5)]
        linear=[v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in parts]
        return sum(a*b for a,b in zip(linear,(.2126,.7152,.0722)))
    x,y=sorted((luminance(a),luminance(b)))
    return (y+.05)/(x+.05)


@pytest.mark.parametrize('holiday',[False,True])
def test_error_text_is_readable_in_each_palette_and_state(holiday):
    c=error_palette(holiday)
    for foreground,background in [('text','surface'),('text','field'),('text','selected'),('muted','disabled')]:
        assert contrast(c[foreground],c[background])>=4.5,(holiday,foreground,background,c)
