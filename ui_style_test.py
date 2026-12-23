"""Windows GUI regression check for dark hover, food choices and transition lifecycle."""
import time
import tkinter as tk
from tkinter import ttk
from pathlib import Path
import ctypes as C
from ctypes import wintypes as W
from PIL import Image
from ui_controls import BG


def exercise_style_controls(app,report_path):
    import mss
    root=app.root;root.deiconify();root.update()
    from branding import APP_NAME,APP_TITLE
    assert root.title()==APP_TITLE
    def settle(seconds=.23):
        end=time.monotonic()+seconds
        while time.monotonic()<end:root.update();time.sleep(.01)
    def button_labels(widget):
        labels=[]
        for child in widget.winfo_children():
            if isinstance(child,ttk.Button):labels.append(child.cget('text'))
            labels.extend(button_labels(child))
        return labels
    assert not {'사용중인 플레이어','이모티콘 만들기','이모티콘 공방'} & set(button_labels(root))
    assert app.count_label.winfo_viewable()
    assert app.completed_count.get()=='완료 0판'
    app.completed_count.set('완료 12판');app.stop()
    assert app.completed_count.get()=='완료 12판'
    app.stop_event.clear();app.completed_count.set('완료 0판')
    from food_templates import FOOD_OPTIONS
    original=app.food_kind.get()
    assert len(app.food_buttons)==3
    for button,(kind,label) in zip(app.food_buttons,FOOD_OPTIONS):
        button.invoke();settle()
        assert app.food_kind.get()==kind and app.food.get()==(kind!='none')
        assert button.instate(('selected',))
        button.configure(state='disabled');before=app.food_kind.get();button.invoke()
        assert app.food_kind.get()==before
        button.configure(state='normal')
    app.food_kind.set(original);app.food_changed()
    assert APP_NAME in [app.header.itemcget(i,'text') for i in app.header.find_all() if app.header.type(i)=='text']
    from choice_control import PLAY_MODES,DIFFICULTY_COLORS
    from choice_control import SmoothChoice,CONTENT_TYPES,SEASON3_ABYSS,popup_position
    from vision import DUNGEONS,SEASON3_DUNGEONS,SEASON3_DIFFICULTIES
    assert isinstance(app.content_box,SmoothChoice) and isinstance(app.dungeon_box,SmoothChoice)
    assert app.content_box.values==CONTENT_TYPES and app.dungeon_box.values==list(DUNGEONS)
    app.content.set('어비스');root.update()
    app.content_box.choose(SEASON3_ABYSS)
    assert app.content.get()==SEASON3_ABYSS
    assert app.dungeon_box.values==list(SEASON3_DUNGEONS)
    assert app.difficulty_box.values==SEASON3_DIFFICULTIES
    assert app.dungeon.get() in SEASON3_DUNGEONS
    app.dungeon_box.choose('진홍의 요람');app.difficulty_box.choose('입문');root.update()
    app.content_box.choose('어비스');root.update()
    app.content_box.choose(SEASON3_ABYSS);root.update()
    assert (app.dungeon.get(),app.difficulty.get())==('진홍의 요람','입문')
    app.content_box.choose('어비스');root.update()
    for choice in (app.content_box,app.dungeon_box):
        choice.open();settle()
        assert choice.popup and choice.popup.winfo_height()>60
        choice.dismiss()
    saved_destination=app.dungeon.get();saved_difficulty=app.difficulty.get()
    app.content_box.choose('레이드');root.update()
    import json
    assert json.loads(app.settings_path.read_text(encoding='utf-8'))['content']=='레이드'
    assert app.content_hint.winfo_ismapped() and app.destination_options.winfo_ismapped()
    assert str(app.start_button['state'])=='normal' and '레이드' in app.status.get()
    assert app.dungeon_box.values==['카브락'] and app.difficulty_box.values==['입문','어려움']
    app.content_box.choose('어비스');root.update()
    assert app.destination_options.winfo_ismapped() and not app.content_hint.winfo_ismapped()
    assert app.dungeon.get()==saved_destination and app.difficulty.get()==saved_difficulty
    assert str(app.start_button['state'])=='normal'
    for dungeon in DUNGEONS:
        app.dungeon_box.choose(dungeon);root.update()
        assert app.dungeon.get()==dungeon
    app.dungeon.set(saved_destination);app.difficulty.set(saved_difficulty)

    app.play_mode.set(PLAY_MODES[1]);root.update()
    assert '다른 던전 가기' in app.mode_hint.get() and str(app.start_button['state'])=='normal'
    assert app.repeat.get()
    app.play_mode.set(PLAY_MODES[0]);root.update()
    assert str(app.start_button['state'])=='normal'
    for title,color in DIFFICULTY_COLORS.items():
        app.difficulty.set(title);root.update()
        assert app.difficulty_box.label.cget('fg')==color
        app.difficulty_box.open();settle()
        popup=app.difficulty_box.popup
        assert popup and popup.winfo_height()>80
        _,work=app.win.monitor_info(app.difficulty_box.winfo_id())
        expected=popup_position(app.difficulty_box.anchor(),popup.winfo_width(),popup.winfo_height(),work)
        observed=popup.winfo_rootx(),popup.winfo_rooty()
        assert max(abs(a-b) for a,b in zip(expected,observed))<=2, (expected,observed)
        app.difficulty_box.dismiss();assert app.difficulty_box.popup is None
    app.difficulty_box.open();settle()
    assert app.difficulty_box.popup is not None
    another=tk.Toplevel(root)
    try:
        another.update()
        another.focus_force();settle()
        assert app.difficulty_box.popup is None
    finally:
        another.destroy()
        root.focus_force()
    app.difficulty.set('매우 어려움')
    button=app.resize_button;button.event_generate('<Enter>');settle()
    color=ttk.Style(root).lookup(button.cget('style'),'background',('active',))
    assert color.lower() not in ('white','#ffffff','#fff','#d9d9d9')
    button.configure(state='disabled');settle()
    disabled=ttk.Style(root).lookup(button.cget('style'),'background',('disabled','active'))
    assert disabled.lower() not in ('white','#ffffff','#fff','#d9d9d9')
    button.configure(state='normal');button.event_generate('<Leave>');settle()
    # Capture only this test app, for visual inspection of the native layout.
    hwnd=app.win.u.GetAncestor(root.winfo_id(),2);rect=W.RECT();origin=W.POINT()
    app.win.u.GetClientRect(hwnd,C.byref(rect));app.win.u.ClientToScreen(hwnd,C.byref(origin))
    assert app.footer.winfo_rooty()+app.footer.winfo_height()<=origin.y+rect.bottom+1
    assert app.footer.winfo_rooty()<=app.count_label.winfo_rooty()
    assert app.count_label.winfo_rooty()+app.count_label.winfo_height()<=origin.y+rect.bottom
    for button in (app.start_button,app.stop_button):
        assert button.winfo_viewable()
        assert app.footer.winfo_rooty()<=button.winfo_rooty()
        assert button.winfo_rooty()+button.winfo_height()<=origin.y+rect.bottom
    screenshot=Path(report_path).with_suffix('.png')
    with mss.mss() as capture:
        shot=capture.grab({'left':origin.x,'top':origin.y,'width':rect.right,'height':rect.bottom})
        Image.frombytes('RGB',shot.size,shot.rgb).save(screenshot)
    return {'hover_stays_dark':True,'food_selection':True,'disabled_click_ignored':True,'button_transition':True,'native_preview':str(screenshot),'footer_visible':True}
