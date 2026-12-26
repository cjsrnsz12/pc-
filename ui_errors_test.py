"""Exercise actual native Tk consent/archive controls without a network connection."""
import tempfile
import time
from pathlib import Path
from types import SimpleNamespace
from error_reports import ReportStore
from errors_ui import ErrorViews
from report_evidence import screenshot
import numpy as np
import tkinter as tk
from tkinter import ttk
from error_theme import configure_error_styles


def exercise_errors(root,report_path=None):
    def widgets(w):
        yield w
        for child in w.winfo_children(): yield from widgets(child)
    def click(dialog, text):
        button = next(w for w in widgets(dialog) if w.winfo_class()=='TButton' and w.cget('text')==text)
        button.invoke(); root.update()
    def settle(predicate):
        deadline=time.monotonic()+5
        while not predicate() and time.monotonic()<deadline:
            root.update(); time.sleep(.01)
        assert predicate()
    def readable(widget,background='background',states=()):
        style=ttk.Style(root);name=widget.cget('style') or widget.winfo_class()
        fg=style.lookup(name,'foreground',states);bg=style.lookup(name,background,states)
        assert fg and bg,(name,states,fg,bg)
        def luminance(color):
            values=[v/65535 for v in root.winfo_rgb(color)]
            values=[v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in values]
            return sum(v*w for v,w in zip(values,(.2126,.7152,.0722)))
        a,b=sorted((luminance(fg),luminance(bg)))
        assert (b+.05)/(a+.05)>=4.5,(name,states,fg,bg)
    def capture(dialog,suffix):
        if not report_path:return
        import mss
        from PIL import Image
        dialog.lift();dialog.focus_force();root.update();time.sleep(.05);root.update()
        with mss.mss() as grabber:
            shot=grabber.grab({'left':dialog.winfo_rootx(),'top':dialog.winfo_rooty(),'width':dialog.winfo_width(),'height':dialog.winfo_height()})
        Image.frombytes('RGB',shot.size,shot.rgb).save(Path(report_path).with_name(Path(report_path).stem+suffix+'.png'))
    class API:
        def __init__(self): self.sent=[];self.photos=[]
        def submit(self, report, name, consent=False, include_screenshot=None):
            assert consent is True
            self.sent.append((report['id'],name))
            if include_screenshot is not None:self.photos.append(include_screenshot)
            return {'ok':True}
        def listing(self, offset):
            return {'reports':[{'id':'test-report','nickname':'검사냥 ERROR TEXT','platform':'pc','app_version':'1.1.76','stop_reason':'입장하기 클릭 오류'}], 'total':1}
    with tempfile.TemporaryDirectory() as folder:
        store=ReportStore(Path(folder));api=API()
        app=SimpleNamespace(root=root,closing=False,running=False)
        view=ErrorViews(app,store,api)
        first=store.record('클릭 실패','검사 로그','1.1.67')
        view.offer_pending();root.update()
        click(view.prompt,'취소')
        assert not api.sent and store.pending() is None
        second=store.record('화면 분석 오류','두 번째 오류','1.1.67')
        view.offer_pending();root.update()
        entry=next(w for w in widgets(view.prompt) if w.winfo_class()=='TEntry')
        entry.insert(0,'검사냥')
        for state in ((),('focus',),('disabled',)):
            readable(entry,'fieldbackground',state)
        capture(view.prompt,'-error-prompt')
        click(view.prompt,'확인 · 공개 전송')
        settle(lambda:second['status']=='sent')
        assert api.sent==[(second['id'],'검사냥')] and ReportStore(folder).name()=='검사냥'
        for index,include in enumerate((False,True)):
            report=store.record('사진 검사 '+str(index),'입장하기 클릭','1.1.75',screenshot=screenshot(np.zeros((1000,800,3),dtype=np.uint8)))
            view.offer_pending();root.update()
            toggle=next(w for w in widgets(view.prompt) if w.winfo_class()=='TCheckbutton')
            if not include:toggle.invoke()
            submit=next(w for w in widgets(view.prompt) if w.winfo_class()=='TButton' and w.cget('text')=='확인 · 공개 전송')
            assert submit.winfo_ismapped() and submit.winfo_rooty()+submit.winfo_height()<=view.prompt.winfo_rooty()+view.prompt.winfo_height()
            click(view.prompt,'확인 · 공개 전송');settle(lambda:report['status']=='sent')
        assert api.photos==[False,True]
        view.open_archive();settle(lambda:view.archive.winfo_exists() and any(getattr(w,'cget',lambda _:'')('text')=='다운로드' for w in widgets(view.archive) if w.winfo_class()=='TButton'))
        table=next(w for w in widgets(view.archive) if isinstance(w,ttk.Treeview))
        settle(lambda:bool(table.get_children()))
        import christmas,christmas_surface
        original=christmas.active;other=christmas_surface.active
        try:
            for holiday in (False,True):
                christmas.active=lambda:holiday;christmas_surface.active=lambda:holiday
                configure_error_styles(root);root.update()
                for state in ((),('selected',),('selected','focus')):readable(table,states=state)
                table.selection_set(table.get_children()[0]);root.update()
                for button in (w for w in widgets(view.archive) if isinstance(w,ttk.Button)):
                    assert button.winfo_ismapped()
                    assert button.winfo_rooty()+button.winfo_height()<=view.archive.winfo_rooty()+view.archive.winfo_height()
                from tkinter import font
                assert int(ttk.Style(root).lookup('Error.Treeview','rowheight'))>=font.Font(table,font=ttk.Style(root).lookup('Error.Treeview','font')).metrics('linespace')+8
                readable(table,states=('selected',))
                capture(view.archive,'-error-list-'+('christmas' if holiday else 'normal'))
        finally:
            christmas.active=original;christmas_surface.active=other;configure_error_styles(root)
        view.archive.destroy()
        return {'cancel_no_upload':True,'nickname_saved':True,'confirm_sends':True,'public_archive':True,'photo_preview_and_choice':True,'error_text_contrast':True,'error_rows_both_themes':True,'error_actions_visible':True}
