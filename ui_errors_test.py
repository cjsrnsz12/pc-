"""Exercise actual native Tk consent/archive controls without a network connection."""
import tempfile
import time
from pathlib import Path
from types import SimpleNamespace
from error_reports import ReportStore
from errors_ui import ErrorViews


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
        def __init__(self): self.sent=[]
        def submit(self, report, name, consent=False):
            assert consent is True
            self.sent.append((report['id'],name));return {'ok':True}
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
        view.open_archive();settle(lambda:view.archive.winfo_exists() and any(getattr(w,'cget',lambda _:'')('text')=='다운로드' for w in widgets(view.archive) if w.winfo_class()=='TButton'))
        view.archive.destroy()
        return {'cancel_no_upload':True,'nickname_saved':True,'confirm_sends':True,'public_archive':True}
