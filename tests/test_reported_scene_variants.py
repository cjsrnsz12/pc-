"""Paired anchors and location guards for user-reported scene lettering."""
from pathlib import Path
import base64,cv2,numpy as np
from vision import Vision
from scene_templates import SCENE_TEMPLATES
ASSETS=Path(__file__).resolve().parents[1]/'assets.json'
def put(frame,name,x,y):
    d=SCENE_TEMPLATES[name];image=cv2.imdecode(np.frombuffer(base64.b64decode(d['png']),np.uint8),0)
    h,w=image.shape;frame[y:y+h,x:x+w]=cv2.cvtColor(image,cv2.COLOR_GRAY2BGR)
def test_result_requires_both_texts_and_correct_position():
    v=Vision(ASSETS);f=np.zeros((1000,800,3),np.uint8);put(f,'alt_clear',300,211)
    assert v.observe(f,'해저에 버려진 신전','어려움').screen!='clear'
    t=v.templates['touch'][0];h,w=t.shape;f[935:935+h,310:310+w]=cv2.cvtColor(t,cv2.COLOR_GRAY2BGR)
    assert v.observe(f,'해저에 버려진 신전','어려움').screen=='clear'
    f[:370]=0;put(f,'alt_clear',300,410)
    assert v.observe(f,'해저에 버려진 신전','어려움').screen!='clear'
def test_skip_is_bounded_to_cutscene_header():
    v=Vision(ASSETS);f=np.zeros((1000,800,3),np.uint8);put(f,'alt_skip',650,51)
    o=v.observe(f,'허상의 정박지','매우 어려움2')
    assert o.screen=='cutscene' and 650<o.points['skip'][0]<780
    f[:]=0;put(f,'alt_skip',300,450)
    assert v.observe(f,'허상의 정박지','매우 어려움2').screen=='unknown'
def test_escape_badge_requires_health_hud():
    v=Vision(ASSETS);f=np.zeros((1000,800,3),np.uint8);put(f,'alt_menu',763,68)
    assert v.observe(f,'해저에 버려진 신전','입문').screen=='unknown'
    f[88:98,85:150]=(20,210,20)
    assert v.observe(f,'해저에 버려진 신전','입문').screen=='field'

def test_live_temple_objective_confirms_inside_without_skill_bar():
    v=Vision(ASSETS);f=np.zeros((1000,800,3),np.uint8);put(f,'alt_menu',763,68);f[88:98,85:150]=(20,210,20)
    put(f,'quest_temple',592,242)
    assert v.observe(f,'해저에 버려진 신전','입문').screen=='field'
    put(f,'quest_revive',648,263)
    assert v.observe(f,'해저에 버려진 신전','입문').screen=='combat'
    assert v.ultimate_target() is None
    assert v.observe(f,'환영의 닻','어려움').screen!='combat'
