"""Exercise actual native Tk consent/archive controls without a network connection."""
import tempfile
import time
from pathlib import Path
from types import SimpleNamespace
from error_reports import ReportStore
from errors_ui import ErrorViews
from report_evidence import screenshot
import numpy as np


def exercise_errors(root):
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
    class API:
        def __init__(self): self.sent=[];self.photos=[]
        def submit(self, report, name, consent=False, include_screenshot=None):
            assert consent is True
            self.sent.append((report['id'],name))
            if include_screenshot is not None:self.photos.append(include_screenshot)
            return {'ok':True}
        def listing(self, offset):
            return {'reports':[], 'total':0}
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
        view.archive.destroy()
        return {'cancel_no_upload':True,'nickname_saved':True,'confirm_sends':True,'public_archive':True,'photo_preview_and_choice':True}
