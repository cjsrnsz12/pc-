"""Verify compact update decision and fixed action footer in a small native window."""
import time
from pathlib import Path
import ctypes as C
from ctypes import wintypes as W
from PIL import Image
from update_notice import UpdateNotice,UpdateOperations
from update_prompt import UpdatePrompt
from ui_controls import RoundScrollbar
from release_notes import grouped_changes


def exercise_update_dialogs(app,report_path):
    import mss
    root=app.root;root.deiconify();root.update()
    import tempfile
    with tempfile.TemporaryDirectory() as directory:
        notice_state=Path(directory)/'release-notice.json'
        assert app.show_installed_changes(notice_state)
        installed=app.installed_notice;root.update()
        assert installed.heading.cget('text')=='업데이트 소식'
        assert not installed.primary.winfo_ismapped() and not installed.file_button.winfo_ismapped()
        assert not installed.footer.winfo_ismapped() and not installed.close_button.winfo_ismapped()
        assert installed.notes.winfo_ismapped()
        # Design-only releases need not invent a bug-fix section.
        changes=installed.release['changes']
        for kind,items in changes.items():
            assert bool(installed.notes.tag_ranges(kind))==bool(items)
        assert not app.show_installed_changes(notice_state)
        installed.close();root.update()
        assert not app.show_installed_changes(notice_state)

    release={'version':'v99.0.0','is_new':True,'notes':'## 새 기능\n- 작은 업데이트 창\n## 개선\n- 둥근 스크롤바\n## 버그 수정\n- 설치 버튼 잘림 수정',
             'changes':grouped_changes('## 새 기능\n- 작은 업데이트 창\n## 개선\n- 둥근 스크롤바\n## 버그 수정\n- 설치 버튼 잘림 수정')}
    def pump(predicate,timeout=6):
        end=time.monotonic()+timeout
        while time.monotonic()<end:
            root.update()
            if predicate():return
            time.sleep(.01)
        raise AssertionError('Update decision test timed out')
    def inside(widget,dialog):
        return (widget.winfo_rooty()>=dialog.winfo_rooty() and
                widget.winfo_rooty()+widget.winfo_height()<=dialog.winfo_rooty()+dialog.winfo_height()+1)
    def settle_layout(notice):
        # Native Windows resize notifications arrive after geometry() returns.
        # Wait for the frame to adopt the client width before measuring text.
        from tkinter import font
        end=time.monotonic()+3
        while time.monotonic()<end:
            root.update()
            if (notice.frame.winfo_width()==notice.dialog.winfo_width()
                    and notice.frame.winfo_height()==notice.dialog.winfo_height()
                    and notice.dialog.winfo_height()>=notice.dialog.minsize()[1]
                    and notice.header.winfo_width()==notice.dialog.winfo_width()-48
                    and notice.notes.winfo_height()>=font.Font(notice.notes,font=notice.notes.cget('font')).metrics('linespace')*2
                    and notice._layout_job is None and notice._reflow_job is None):
                return
            time.sleep(.01)
        raise AssertionError(('Update dialog did not settle after resizing',notice.dialog.geometry(),notice.dialog.state(),notice.dialog.winfo_ismapped(),notice.frame.winfo_width(),notice.frame.winfo_reqwidth(),notice.header.winfo_width(),notice.header.winfo_reqwidth(),notice._layout_job,notice._reflow_job,notice.dialog.winfo_height(),notice.dialog.minsize(),notice.frame.winfo_height(),notice.header.winfo_height(),notice.header.winfo_reqheight(),notice.footer.winfo_height(),notice.footer.winfo_reqheight(),notice.notes.winfo_height(),font.Font(notice.notes,font=notice.notes.cget('font')).metrics('linespace')))
    called=[];closed=[];centers=[];old_center=app.open_download_center;app.open_download_center=lambda:centers.append(True) or True
    old_close=app.close;app.close=lambda:closed.append(True)
    def download(r,p,report,cancel):Path(p).write_bytes(b'MZ-test');report(7,7);called.append('download');return p
    def prepare(p,*args):f=Path(p).parent/'test-plan.json';f.write_text('{}');called.append('prepare');return f
    def launch(p):called.append('launch')
    notice=UpdateNotice(app,release,UpdateOperations(download,prepare,launch));app.update_notice=notice;app.update_dialog=notice.dialog
    prompt=None
    try:
        from tkinter import font
        from tkinter import ttk
        labels=(notice.heading,notice.version,notice.status_label,notice.hint_label)
        original_fonts=[w.cget('font') for w in labels]
        original_note_font=notice.notes.cget('font')
        for points in (10,16,20):
            for label in labels:label.configure(font=('맑은 고딕',points))
            notice.notes.configure(font=('맑은 고딕',points))
            for button in notice.action_buttons:ttk.Style(button).configure(button.cget('style'),font=('맑은 고딕',points))
            for width in (520,600,700):
                notice.dialog.geometry(f'{width}x450');settle_layout(notice)
                for widget in (*labels,*notice.action_buttons,*notice.legend_labels):
                    assert inside(widget,notice.dialog), (points,width,widget)
                    assert widget.winfo_rootx()>=notice.dialog.winfo_rootx()
                    assert widget.winfo_rootx()+widget.winfo_width()<=notice.dialog.winfo_rootx()+notice.dialog.winfo_width()+1, (points,width,str(widget),widget.cget('text'),widget.winfo_reqwidth(),widget.winfo_width(),widget.winfo_rootx(),notice.dialog.winfo_width(),notice.dialog.winfo_rootx())
                    assert widget.winfo_height()>=widget.winfo_reqheight()
                line=font.Font(notice.notes,font=notice.notes.cget('font')).metrics('linespace')
                assert notice.notes.winfo_height()>=line*2
        for label,original in zip(labels,original_fonts):label.configure(font=original)
        notice.notes.configure(font=original_note_font)
        for button in notice.action_buttons:ttk.Style(button).configure(button.cget('style'),font=('맑은 고딕',10))
        notice.dialog.geometry('600x450');settle_layout(notice)
        assert inside(notice.primary,notice.dialog) and inside(notice.close_button,notice.dialog)
        assert isinstance(notice.scroll,RoundScrollbar)
        assert notice.scroll.winfo_viewable() and notice.scroll.winfo_width()>=12
        assert notice.scroll.last-notice.scroll.first<.999
        assert notice.scroll.itemcget(notice.scroll._thumb,'state')=='normal'
        assert notice.scroll.cget('background')=='#09101b'
        hwnd=app.win.u.GetAncestor(notice.dialog.winfo_id(),2);rect=W.RECT();origin=W.POINT()
        app.win.u.GetClientRect(hwnd,C.byref(rect));app.win.u.ClientToScreen(hwnd,C.byref(origin))
        preview=Path(report_path).with_name('abyss-dialog.png')
        with mss.mss() as capture:
            shot=capture.grab({'left':origin.x,'top':origin.y,'width':rect.right,'height':rect.bottom})
            Image.frombytes('RGB',shot.size,shot.rgb).save(preview)
        prompt=UpdatePrompt(app,release);app.update_prompt=prompt;root.update()
        assert inside(prompt.primary,prompt.dialog) and inside(prompt.details,prompt.dialog)
        outer=W.RECT();phwnd=app.win.u.GetAncestor(prompt.dialog.winfo_id(),2)
        app.win.u.GetWindowRect(phwnd,C.byref(outer));_,work=app.win.monitor_info(phwnd)
        assert outer.top>=work[1] and outer.bottom<=work[3]
        prompt.center_button.invoke();assert centers==[True] and called==[]
        prompt.primary.invoke();pump(lambda:bool(closed))
        assert prompt.closed and centers==[True] and called==['download','prepare','launch']
        return {'small_window_install_visible':True,'compact_prompt_visible':True,'prompt_button_downloads_in_app':True,'separate_download_center':True,'rounded_scrollbar':True,'large_font_text_visible':True,'dialog_preview':str(preview)}
    finally:
        if prompt and not prompt.closed:prompt.close()
        notice.phase='idle';notice.close();app.open_download_center=old_center;app.close=old_close
