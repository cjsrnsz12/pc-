"""Exercise the actual settings methods without requiring a Windows display."""
import ast
from pathlib import Path
from types import SimpleNamespace
from choice_control import CONTENT_TYPES, PLAY_MODES, SEASON3_ABYSS
from vision import DUNGEONS, DIFFICULTIES, SEASON3_DUNGEONS, SEASON3_DIFFICULTIES

class Value:
    def __init__(self,value):self.value=value
    def get(self):return self.value
    def set(self,value):self.value=value

class Widget:
    def dismiss(self):pass
    def grid(self):pass
    def grid_remove(self):pass
    def pack(self,**_):pass
    def pack_forget(self):pass
    def configure(self,**_):pass


def methods():
    tree=ast.parse((Path(__file__).resolve().parents[1]/'app.py').read_text(encoding='utf-8'))
    cls=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='App')
    selected=[n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name in ('content_changed','collect_settings','destination_changed')]
    scope=dict(globals(),RAID_DIFFICULTIES=['입문','어려움'])
    exec(compile(ast.Module(body=selected,type_ignores=[]),'app.py','exec'),scope)
    return scope


def test_season_choices_persist_independently_and_retain_party_mode():
    scope=methods()
    app=SimpleNamespace(_active_content='어비스',_content_values={
        '어비스':('흩어진 물길','매우 어려움2'),
        SEASON3_ABYSS:('해저에 버려진 신전','어려움'),
        '레이드':('카브락','입문'),'심층':('현재 화면의 구역','매우 어려움')},
        content=Value(SEASON3_ABYSS),dungeon=Value('흩어진 물길'),difficulty=Value('매우 어려움2'),
        play_mode=Value(PLAY_MODES[1]),repeat=Value(True),food_kind=Value('none'),settings={},
        play_mode_changed=lambda:None,log=lambda _:None)
    for name in ('dungeon_box','difficulty_box','mode_label','mode_box','destination_options','content_hint'):
        setattr(app,name,Widget())
    change=lambda:scope['content_changed'](app)
    change()
    assert SEASON3_ABYSS in CONTENT_TYPES
    assert app.dungeon_box.values==list(SEASON3_DUNGEONS)
    assert app.difficulty_box.values==SEASON3_DIFFICULTIES
    for dungeon in SEASON3_DUNGEONS:
        app.dungeon.set(dungeon);scope['destination_changed'](app)
        assert app.difficulty.get()=='어려움'
    app.difficulty.set('입문')
    saved=scope['collect_settings'](app)
    assert (saved['season3_dungeon'],saved['season3_difficulty'])==('진홍의 요람','입문')
    assert (saved['abyss_dungeon'],saved['abyss_difficulty'])==('흩어진 물길','매우 어려움2')
    app.content.set('어비스');change()
    assert (app.dungeon.get(),app.difficulty.get())==('흩어진 물길','매우 어려움2')
    assert app.dungeon_box.values==list(DUNGEONS) and app.difficulty_box.values==DIFFICULTIES
    assert app.play_mode.get()==PLAY_MODES[1]
    app.content.set('레이드');change()
    app.content.set(SEASON3_ABYSS);change()
    assert (app.dungeon.get(),app.difficulty.get())==('진홍의 요람','입문')
    assert app.play_mode.get()==PLAY_MODES[0]  # existing raid mode restriction
