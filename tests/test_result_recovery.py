from pathlib import Path
import cv2
import numpy as np
import pytest
from vision import Vision
from engine import Controller,Observation,State

ROOT=Path(__file__).resolve().parents[1]

def put(v,frame,name,point,scale):
    text=cv2.resize(v.templates[name][0],None,fx=scale,fy=scale)
    h,w=text.shape;x,y=point
    frame[y:y+h,x:x+w]=cv2.cvtColor(text,cv2.COLOR_GRAY2BGR)
    return x+w//2,y+h//2

@pytest.mark.parametrize('scale',[.8,1.1,1.25])
def test_scaled_reward_is_found_at_actual_current_button_positions(scale):
    v=Vision(ROOT/'assets.json');f=np.zeros((1000,800,3),np.uint8)
    target=put(v,f,'retry',(360,820),scale);put(v,f,'exit',(120,820),scale)
    o=v.observe(f,'허상의 정박지','매우 어려움',after_clear=True)
    assert o.screen=='reward' and o.points['retry']==target
    c=Controller();c.step(Observation('clear'),0)
    assert c.step(o,1).point==target


def test_partial_result_cannot_click_and_clear_context_survives_transient_combat():
    v=Vision(ROOT/'assets.json');f=np.zeros((1000,800,3),np.uint8)
    put(v,f,'retry',(360,820),1.25)
    assert v.observe(f,'허상의 정박지','매우 어려움',after_clear=True).screen!='reward'
    c=Controller();assert c.step(Observation('clear'),0).key=='clear'
    assert c.step(Observation('combat'),1) is None and c.clear_clicked
    assert c.state==State.CLEAR


def test_verified_dungeon_list_after_clear_can_resume_selection():
    c=Controller();c.step(Observation('clear'),0)
    o=Observation('list',{'dungeon':(240,520)},dungeon='허상의 정박지')
    assert c.step(o,1).key=='dungeon'
    assert not c.combat_latched and not c.clear_clicked


def test_scaled_clear_and_touch_are_both_required():
    v=Vision(ROOT/'assets.json');f=np.zeros((1000,800,3),np.uint8)
    put(v,f,'clear',(230,180),1.25)
    assert v.observe(f,'허상의 정박지','매우 어려움').screen!='clear'
    put(v,f,'touch',(240,840),1.25)
    assert v.observe(f,'허상의 정박지','매우 어려움').screen=='clear'


def test_matching_popup_has_priority_over_reward_background():
    v=Vision(ROOT/'assets.json');f=np.zeros((1000,800,3),np.uint8)
    put(v,f,'retry',(360,930),1);put(v,f,'exit',(120,930),1)
    put(v,f,'matching',(145,550),1)
    assert v.observe(f,'허상의 정박지','매우 어려움',after_clear=True).screen=='matching'


def test_boss_result_can_be_found_over_visible_game_hud(monkeypatch):
    v = Vision(ROOT / 'assets.json')
    frame = np.zeros((1000, 800, 3), np.uint8)
    frame[85:105, 80:214] = (30, 200, 30)
    monkeypatch.setattr(v, 'combat_hud', lambda _: True)
    put(v, frame, 'clear', (230, 180), 1.25)
    assert v.observe(frame, '허상의 정박지', '매우 어려움', after_clear=True).screen == 'combat'
    put(v, frame, 'touch', (240, 840), 1.25)
    assert v.observe(frame, '허상의 정박지', '매우 어려움').screen == 'combat'
    result = v.observe(frame, '허상의 정박지', '매우 어려움', after_clear=True)
    assert result.screen == 'clear'
    assert Controller().step(result, 0).key == 'clear'


def test_restart_notice_entry_requires_requested_outline_on_two_frames():
    from recognition_timing import same_detection

    frame = np.zeros((1000, 800, 3), np.uint8)
    notice = (206, 52, 594, 206)
    frame[204, 272:353] = (0, 40, 255)
    assert Vision.visible_difficulty_outline(frame, notice) == '매우 어려움2'
    frame[204, 175:244] = (0, 40, 255)
    assert not Vision.visible_difficulty_outline(frame, notice)
    frame[204, 272:353] = 0
    assert Vision.visible_difficulty_outline(frame, notice) == '매우 어려움'

    controller = Controller(difficulty='매우 어려움2', party=True)
    wrong = Observation('detail', {'enter': (400, 950)}, dungeon=controller.dungeon,
                        difficulty='매우 어려움', restart_entry=True)
    assert controller.step(wrong, 0) is None
    right = Observation('detail', wrong.points, dungeon=controller.dungeon,
                        difficulty='매우 어려움2', restart_entry=True)
    assert not same_detection(wrong, right)
    assert same_detection(right, right)
    assert controller.step(right, 1).key == 'enter'
