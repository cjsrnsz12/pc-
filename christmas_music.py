"""Bundled user-provided Christmas recording, limited to the event and foreground app."""
import json
import os
import tempfile
from pathlib import Path
from tkinter import ttk
from christmas import active
from ui_controls import smooth_buttons


class WinLoop:
    def __init__(self,path):self.path=Path(path)
    def play(self):
        import winsound
        winsound.PlaySound(str(self.path),winsound.SND_FILENAME|winsound.SND_ASYNC|winsound.SND_LOOP|winsound.SND_NODEFAULT)
    def stop(self):
        import winsound
        winsound.PlaySound(None,0)


class SilentLoop:
    def play(self):pass
    def stop(self):pass


class MusicPolicy:
    def __init__(self,player):
        self.player=player;self.playing=False;self.closed=False;self.failed=False;self.error=''
    def update(self,day,foreground,enabled):
        wanted=day and foreground and enabled and not self.closed
        if not wanted:
            self.failed=False
            if self.playing:
                try:self.player.stop()
                except Exception:self.error="음악을 중지하지 못했습니다."
                finally:self.playing=False
        elif not self.playing and not self.failed:
            try:self.player.play();self.playing=True;self.error=''
            except Exception:
                self.failed=True;self.error='음악을 재생하지 못했습니다.'
        return self.playing
    def close(self):
        self.closed=True
        try:self.update(False,False,False)
        except Exception:pass


class MusicPreference:
    def __init__(self,path):
        self.path=Path(path)
        try:self.enabled=json.loads(self.path.read_text(encoding='utf-8')).get('enabled',True) is not False
        except (OSError,ValueError,AttributeError):self.enabled=True
    def save(self,enabled):
        self.path.parent.mkdir(parents=True,exist_ok=True)
        fd,name=tempfile.mkstemp(dir=self.path.parent,suffix='.tmp')
        try:
            with os.fdopen(fd,'w',encoding='utf-8') as output:json.dump({'enabled':bool(enabled)},output)
            Path(name).replace(self.path);self.enabled=bool(enabled)
        finally:Path(name).unlink(missing_ok=True)


class MusicPanel:
    def __init__(self,app,parent,header,asset,preference,allow_audio=True):
        self.app=app;self.root=app.root;self.header=header;self.preference=MusicPreference(preference)
        self.policy=MusicPolicy(WinLoop(asset) if allow_audio else SilentLoop())
        self.row=ttk.Frame(parent);self.label=ttk.Label(self.row,text='크리스마스 BGM · All I Want for Christmas Is You',style='Muted.TLabel',wraplength=450);self.label.pack(side='left')
        self.button=ttk.Button(self.row,command=self.toggle);self.button.pack(side='right')
        self.label.pack_forget();self.label.pack(side='left',fill='x',expand=True)
        self.row.bind('<Configure>',lambda e:self.label.configure(wraplength=max(180,e.width-self.button.winfo_reqwidth()-12)))
        self.shown=None;self.job=None;smooth_buttons(self.row);self.tick()
    def toggle(self):
        try:self.preference.save(not self.preference.enabled)
        except OSError:
            self.label.configure(text='소리 설정을 저장하지 못했습니다.');return
        self.refresh()
    def refresh(self):
        day=active()
        if day!=self.shown:
            self.shown=day
            if day:self.row.pack(fill='x',after=self.header,pady=(0,8))
            else:self.row.pack_forget()
        self.button.configure(text='음악 끄기' if self.preference.enabled else '음악 켜기')
        foreground=bool(self.root.winfo_viewable() and self.root.focus_displayof())
        self.policy.update(day,foreground,self.preference.enabled)
        self.label.configure(text=self.policy.error or '크리스마스 BGM · All I Want for Christmas Is You')
    def tick(self):
        if self.app.closing:return
        self.refresh();self.job=self.root.after(500,self.tick)
    def close(self):
        if self.job:self.root.after_cancel(self.job);self.job=None
        self.policy.close()
