from clips import Buffer, prune
from PIL import Image
import json

def test_detect_clip(tmp_path):
    old=tmp_path/'session-previous'
    old.mkdir()
    buf=Buffer(tmp_path)
    for t in range(0,20000,500):
        im=Image.new('RGB',(64,48),'black')
        if t in [5000,5500]:im.paste((221,17,17),(20,20,30,28))
        buf.sample(t,['W'],1,2)
        buf.image(t,im)
    buf.flush()
    p=next(tmp_path.glob('session-auto-*'))
    assert len(list(p.glob('*.jpg')))==3 and (p/'5000.jpg').exists()
    assert json.loads((p/'summary.json').read_text())['trigger_ms']==5000
    assert len(list(tmp_path.iterdir()))==2
    prune(tmp_path,40,100)
    assert not p.exists() and old.exists()

def test_static_no_disk(tmp_path):
    buf=Buffer(tmp_path)
    for t in range(0,20000,500):buf.image(t,Image.new('RGB',(64,48),'blue'))
    buf.flush()
    assert not list(tmp_path.iterdir())
