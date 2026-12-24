from christmas import season_color
"""Dark, colored dropdown anchored to its selection control."""
import ctypes as C
from ctypes import wintypes as W
import sys
import tkinter as tk

from windows import WindowError, monitor_rectangles

DIFFICULTY_COLORS={'입문':season_color('#a084ff'),'어려움':season_color('#ffc454'),'매우 어려움':season_color('#ff6547'),'매우 어려움2':season_color('#ff6547')}
SEASON3_ABYSS = '시즌3 어비스'
SEASON3_NOTICE = '어비스 시즌2 · 시즌3 지원'
CONTENT_TYPES=['어비스',SEASON3_ABYSS,'레이드','심층']
PLAY_MODES=['함께하기*솔로 반복','함께하기*파티 반복','함께하기*파티원 모드','혼자하기']

_LEGACY_PLAY_MODES = {
    '솔로 플레이': PLAY_MODES[0],
    '파티 플레이': PLAY_MODES[1],
    '파티 플레이 (3인 제한 · 우만)': PLAY_MODES[1],
    '파티원 모드': PLAY_MODES[2],
}


def normalize_play_mode(value):
    if not isinstance(value, str):
        return PLAY_MODES[0]
    value = value.removesuffix(' · 준비 중')
    return _LEGACY_PLAY_MODES.get(value, value if value in PLAY_MODES else PLAY_MODES[0])


def popup_position(anchor, width, height, work):
    x, top, bottom = anchor
    left, work_top, right, work_bottom = work
    x = max(left, min(x, right - width))
    if bottom + height <= work_bottom:
        y = bottom
    elif top - height >= work_top:
        y = top - height
    elif work_bottom - bottom >= top - work_top:
        y = max(work_top, work_bottom - height)
    else:
        y = work_top
    return x, y


def _native_window(user32, widget):
    return user32.GetAncestor(widget.winfo_id(), 2) or widget.winfo_id()


class SmoothChoice(tk.Frame):
    def __init__(self,parent,textvariable,values,colors=None,command=None,disabled_values=(),**kwargs):
        super().__init__(parent,bg=season_color('#263550'),highlightthickness=1,highlightbackground=season_color('#455577'),**kwargs)
        self.variable=textvariable;self.values=list(values);self.colors=colors or {};self.command=command
        self.disabled_values=frozenset(disabled_values)
        self.disabled=False;self.popup=None;self.job=None
        self.label=tk.Label(self,textvariable=textvariable,bg=season_color('#263550'),anchor='w',padx=10,pady=8,font=('맑은 고딕',10))
        self.label.pack(side='left',fill='both',expand=True)
        self.arrow=tk.Label(self,text='⌄',bg=season_color('#263550'),fg=season_color('#b9cbea'),padx=8);self.arrow.pack(side='right',fill='y')
        for w in (self,self.label,self.arrow):w.bind('<Button-1>',self.open)
        self.configure(takefocus=True);self.bind('<Return>',self.open);self.bind('<space>',self.open)
        self.trace=self.variable.trace_add('write',self.repaint)
        self.bind('<Destroy>',self.cleanup,add='+');self.repaint()

    def repaint(self,*_):
        self.label.configure(fg=season_color('#728098') if self.disabled else self.colors.get(self.variable.get(),season_color('#edf2ff')))

    def configure(self,cnf=None,**kwargs):
        state=kwargs.pop('state',None)
        if state is not None:
            self.disabled=state=='disabled'
            if self.disabled:self.dismiss()
            self.repaint()
        return super().configure(cnf,**kwargs)

    config=configure

    def choose(self,value):
        if self.disabled or value in self.disabled_values:return
        self.variable.set(value);self.dismiss()
        if self.command:self.command()

    def open(self,event=None):
        if self.disabled:return
        if self.popup is not None:self.dismiss();return
        self.update_idletasks()
        popup=self.popup=tk.Toplevel(self);popup.withdraw();popup.overrideredirect(True)
        popup.configure(bg=season_color('#455577'));popup.transient(self.winfo_toplevel())
        panel=tk.Frame(popup,bg=season_color('#111c30'),padx=1,pady=1);panel.pack(fill='both',expand=True,padx=1,pady=1)
        for value in self.values:
            unavailable=value in self.disabled_values
            prefix='✓  ' if value==self.variable.get() else '    '
            label=tk.Label(panel,text=prefix+value,anchor='w',bg=season_color('#111c30'),
                           fg=season_color('#8291aa') if unavailable else self.colors.get(value,season_color('#edf2ff')),
                           padx=10,pady=10,font=('맑은 고딕',10))
            label.pack(fill='x')
            if not unavailable:
                label.bind('<Enter>',lambda e:e.widget.configure(bg=season_color('#293c58')))
                label.bind('<Leave>',lambda e:e.widget.configure(bg=season_color('#111c30')))
                label.bind('<Button-1>',lambda e,v=value:self.choose(v))
        popup.update_idletasks()
        width=max(self.winfo_width(),panel.winfo_reqwidth()+2)
        height=panel.winfo_reqheight()+2
        anchor=self.anchor()
        work=(0,0,self.winfo_screenwidth(),self.winfo_screenheight())
        user32=None
        if sys.platform=='win32':
            user32=C.WinDLL('user32',use_last_error=True)
            user32.GetAncestor.argtypes=[W.HWND,W.UINT]
            user32.GetAncestor.restype=W.HWND
            user32.GetForegroundWindow.restype=W.HWND
            owner=_native_window(user32,self.winfo_toplevel())
            try:
                _,work=monitor_rectangles(user32,self.winfo_id())
            except WindowError:
                pass
        x,y=popup_position(anchor,width,height,work)
        if user32 is None:
            popup.geometry(f'{width}x{height}{x:+d}{y:+d}')
        else:
            # Win32 accepts signed desktop coordinates. Tk interprets a minus
            # offset as a distance from the opposite screen edge.
            popup.geometry(f'{width}x{height}')
        popup.deiconify()
        popup.update_idletasks()
        if user32 is not None:
            popup_hwnd=_native_window(user32,popup)
            user32.SetWindowPos.argtypes=[W.HWND,W.HWND,C.c_int,C.c_int,C.c_int,C.c_int,W.UINT]
            if not user32.SetWindowPos(popup_hwnd,None,x,y,width,height,0x0014):
                self.dismiss()
                return
        popup.lift()
        popup.grab_set()
        popup.focus_set()
        popup.bind('<Escape>',lambda _:self.dismiss())
        popup.bind('<FocusOut>',lambda _:self.after_idle(self.close_if_unfocused))
        popup.bind('<Button-1>',self.outside,add='+')
        def watch():
            self.job=None
            if self.popup is not popup:
                return
            if self.anchor()!=anchor or (user32 is not None and user32.GetForegroundWindow() not in (owner,popup_hwnd)):
                self.dismiss()
                return
            self.job=self.after(20,watch)
        self.job=self.after(20,watch)

    def anchor(self):
        top=self.winfo_rooty()
        return self.winfo_rootx(),top,top+self.winfo_height()

    def outside(self,event):
        if self.popup and not (0<=event.x_root-self.popup.winfo_rootx()<self.popup.winfo_width() and 0<=event.y_root-self.popup.winfo_rooty()<self.popup.winfo_height()):self.dismiss()

    def close_if_unfocused(self):
        if self.popup:
            focus=self.popup.focus_displayof()
            if focus is None or focus.winfo_toplevel()!=self.popup:
                self.dismiss()

    def dismiss(self):
        if self.job:self.after_cancel(self.job);self.job=None
        if self.popup:
            popup=self.popup;self.popup=None
            try:popup.grab_release();popup.destroy()
            except tk.TclError:pass

    def cleanup(self,event):
        if event.widget is self:
            self.dismiss();self.variable.trace_remove('write',self.trace)
