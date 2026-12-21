"""Regression captures: new season list, scrolled old season and three entry screens."""
import base64
import json
from pathlib import Path
import cv2
import numpy as np
import pytest
from engine import Controller, Observation, State
from vision import Vision, DUNGEONS, SEASON3_DUNGEONS
from list_centering import AbyssListScroll, held_drag

ROOT=Path(__file__).resolve().parents[1]
PATCHES=json.loads((ROOT/'tests/fixtures/abyss-seasons.json').read_text())

def frame(name):
    f=np.zeros((1000,800,3),np.uint8)
    for p in PATCHES[name]:
        x,y,x2,y2=p['box']
        f[y:y2,x:x2]=cv2.imdecode(np.frombuffer(base64.b64decode(p['png']),np.uint8),1)
    return f

@pytest.mark.parametrize('size',[(800,1000),(784,980),(640,800)])
@pytest.mark.parametrize('dungeon',DUNGEONS)
def test_old_season_requires_scroll_then_finds_each_name(size,dungeon):
    v=Vision(ROOT/'assets.json');c=Controller(dungeon,party=True)
    top=v.observe(cv2.resize(frame('list'),size),dungeon,'어려움')
    assert top.screen=='list' and top.list_scroll_needed and 'dungeon' not in top.points
    assert c.step(top,0) is None
    bottom=v.observe(cv2.resize(frame('scrolled'),size),dungeon,'어려움')
    assert bottom.screen=='list' and not bottom.list_scroll_needed and bottom.dungeon==dungeon
    action=c.step(bottom,2)
    assert action.key=='dungeon' and action.point==bottom.points['dungeon']
    assert 680<action.point[1]<950

@pytest.mark.parametrize('size',[(800,1000),(784,980),(640,800)])
@pytest.mark.parametrize('dungeon,key',SEASON3_DUNGEONS.items())
def test_new_season_list_and_details_use_existing_repeat_flow(size,dungeon,key):
    v=Vision(ROOT/'assets.json');c=Controller(dungeon,'어려움',party=True)
    observe=lambda name:v.observe(cv2.resize(frame(name),size),dungeon,'어려움')
    for t in (0,30):
        top=observe('list')
        assert top.screen=='list' and not top.list_scroll_needed
        assert c.step(top,t).key=='dungeon'
        detail=observe(key)
        assert detail.dungeon==dungeon and detail.difficulty=='어려움'
        assert detail.together and detail.encounter
        assert c.step(detail,t+1).key=='enter'
        c.step(Observation('combat'),t+2)
        assert c.step(Observation('clear'),t+3).key=='clear'
        assert c.step(Observation('reward',{'other':(550,950)}),t+4).key=='other'
    assert c.repeats==1  # initial entry plus one confirmed repeat

@pytest.mark.parametrize('dungeon,key',SEASON3_DUNGEONS.items())
def test_new_season_wrong_destination_still_blocks_entry(dungeon,key):
    v=Vision(ROOT/'assets.json')
    wrong=next(n for n in SEASON3_DUNGEONS if n!=dungeon)
    c=Controller(wrong,'어려움',party=True)
    assert c.step(v.observe(frame(key),wrong,'어려움'),0) is None
    assert c.state==State.BLOCKED


def test_list_drag_retries_waits_and_rearms_on_reward_reentry():
    s=AbyssListScroll();top=Observation('list',list_scroll_needed=True)
    assert not s.observe(top,0) and s.observe(top,.1)
    s.completed(.2)
    assert not s.observe(top,.3) and not s.observe(top,.8) and s.observe(top,1)
    s.completed(1)
    for screen in ('unknown','mission'):
        assert not s.observe(Observation(screen),2)
        assert s.attempts==2
    assert not s.observe(Observation('list',{'dungeon':(250,900)}),2)
    assert not s.observe(Observation('detail'),3) and s.attempts==0
    assert not s.observe(Observation('reward'),4)
    assert not s.observe(top,5) and s.observe(top,5.1)

@pytest.mark.parametrize('screen',['unknown','detail','reward','menu','combat','dead'])
def test_no_drag_outside_verified_list(screen):
    s=AbyssListScroll()
    for n in range(5):assert not s.observe(Observation(screen,list_scroll_needed=True),n)


def test_held_drag_press_hold_move_release():
    calls=[]
    assert held_drag(lambda pressed:calls.append(('move',pressed)) or True,
                     lambda phase:calls.append(phase),lambda:True,
                     lambda dt:calls.append(('wait',dt)) or False)
    assert calls==[('move',False),('wait',.08),'down',('wait',.12),('move',True),'up']

@pytest.mark.parametrize('failure',['cancel','focus','press','move'])
def test_interrupted_drag_always_releases(failure):
    phases=[]
    def send(phase):
        phases.append(phase)
        if phase=='down' and failure=='press':raise RuntimeError('press failed')
    def move(pressed):
        if pressed and failure=='move':raise RuntimeError('move failed')
        return True
    def ready():return not(failure=='focus' and 'down' in phases)
    def wait(_):return failure=='cancel' and 'down' in phases
    if failure in ('press','move'):
        with pytest.raises(RuntimeError):held_drag(move,send,ready,wait)
    else:assert not held_drag(move,send,ready,wait)
    assert phases==['down','up']


def test_inactive_drag_never_presses():
    calls=[]
    assert not held_drag(lambda _:calls.append('move'),calls.append,lambda:False,lambda _:False)
    assert calls==[]

@pytest.mark.parametrize('size',[(800,1000),(640,800)])
@pytest.mark.parametrize('interrupt',['none','cancel','focus','resize'])
def test_windows_drag_maps_client_coordinates_and_releases(size,interrupt):
    from types import SimpleNamespace
    from windows import Windows
    win=object.__new__(Windows)
    points=[];phases=[];rect=(100,80,*size)
    win.ensure_game=lambda _:None
    win.require_control_permission=lambda _:None
    win.active=lambda _:not(interrupt=='focus' and phases==['down'])
    win.rect=lambda _: (100,80,size[0]+1,size[1]) if interrupt=='resize' and phases==['down'] else rect
    def cursor(out):out._obj.x=110;out._obj.y=90;return 1
    win.u=SimpleNamespace(GetCursorPos=cursor,SetCursorPos=lambda x,y:points.append((x,y)) or 1)
    win._mouse_sender=lambda *point: phases.append
    cancel=SimpleNamespace(is_set=lambda:False,wait=lambda _:interrupt=='cancel' and phases==['down'])
    success=win.drag_abyss_list(1,cancel)
    assert success==(interrupt=='none')
    assert phases==['down','up']
    center=(100+size[0]//2,80+size[1]//2)
    assert center in points
    if success:assert points[-1]==(center[0],80+round(270*size[1]/1000))
    else:assert points[-1]==center
