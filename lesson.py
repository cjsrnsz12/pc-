import os,time,ctypes as C,ctypes.wintypes as W,shutil,csv,json,uuid
from tkinter import ttk,messagebox
from pathlib import Path
from judge import Judge,LABEL,KEYS as MOVE
KEYS={**{ord(k):k for k in 'WASD123456'},32:'Space',112:'F1',1:'Left',2:'Right'}

def summarize(path):
    counts={}
    prev=set()
    total=frames=0
    with (path/'actions.csv').open(encoding='utf8') as f:
        for row in csv.DictReader(f):
            now=set(row['held'].split())
            for key in now-prev: counts[key]=counts.get(key,0)+1
            prev=now
            total=int(row['ms'])
            frames+=bool(row['frame'])
    result=dict(elapsed_ms=total,frames=frames,presses=counts)
    (path/'summary.json').write_text(json.dumps(result,indent=2),encoding='utf8')
    return result

class Panel:
    live=False
    def __init__(self,app,base,header):
        self.app,self.base=app,base
        self.btn=ttk.Button(header,text='실시간 판단',command=self.show)
        self.btn.pack(side='right',padx=5)
        self.job=None
    def show(self):
        import tkinter as tk
        if getattr(self,'box',None) and self.box.winfo_exists():
            self.box.lift();return
        self.base.mkdir(parents=True,exist_ok=True)
        b=self.box=tk.Toplevel(self.app.root)
        b.title('냐크로  |  실시간 판단')
        ttk.Label(b,text='화면 중앙 기준 8방향 판단 · 화면과 입력 저장 없음\nF10 일시정지/재개 · 채팅 전 반드시 정지하세요.\n붉은 스킬 효과를 오인할 수 있습니다. 기존 기록은 아래에서 관리하세요.',padding=14).pack()
        self.move=tk.BooleanVar(value=False)
        self.option=ttk.Checkbutton(b,text='짧은 WASD 이동 허용 (시험 기능)',variable=self.move)
        self.option.pack()
        self.hint=ttk.Label(b,text='대기',font=('맑은 고딕',19,'bold'))
        self.hint.pack()
        self.status=ttk.Label(b,text='판단 대기',padding=6);self.status.pack()
        row=ttk.Frame(b);row.pack()
        for label,fn in [('판단 시작',self.arm),('일시정지',self.pause),('종료',self.stop)]:
            ttk.Button(row,text=label,command=fn).pack(side='left')
        self.stats=ttk.Label(b);self.stats.pack(pady=4)
        self.list=tk.Listbox(b,width=52,height=6)
        self.list.pack(pady=10)
        self.refresh()
        row=ttk.Frame(b);row.pack(pady=8)
        for label,op in [('기록 보기','open'),('ZIP 내보내기','zip'),('삭제','delete')]:
            ttk.Button(row,text=label,command=lambda k=op:self.manage(k)).pack(side='left')
        b.protocol('WM_DELETE_WINDOW',lambda:(self.stop(),b.destroy()))
    def refresh(self):
        self.list.delete(0,'end')
        auto=0
        for p in sorted(self.base.glob('session-*'),reverse=True):
            if p.is_dir(): self.list.insert('end',p.name)
            if p.name.startswith('session-auto-') and p.is_dir():auto+=1
        self.stats.config(text=f'자동 저장 {auto}건 · 기존 기록 {self.list.size()-auto}건 · 이전 보관함')
    def manage(self,op):
        from tkinter import filedialog
        if not self.list.curselection():return
        p=self.base/self.list.get(self.list.curselection()[0])
        if self.live:return messagebox.showinfo("실시간 판단","분석 종료 후 관리하세요.",parent=self.box)
        if p.is_symlink() or p.resolve().parent!=self.base.resolve():return
        if op=='open':os.startfile(p)
        elif op=='delete' and messagebox.askyesno('삭제',p.name+' 기록을 영구 삭제할까요?',parent=self.box):
            shutil.rmtree(p);self.refresh()
        elif op=='zip':
            dest=filedialog.asksaveasfilename(parent=self.box,initialfile=p.name+'.zip',defaultextension='.zip')
            if dest:
                if self.base.resolve() in Path(dest).resolve().parents:
                    messagebox.showwarning('저장','녹화 폴더 밖에 저장하세요.',parent=self.box);return
                shutil.make_archive(dest.removesuffix('.zip'),'zip',p)
    def arm(self):
        a=self.app
        if self.live or a.running or a.installing or a.sizing_busy:return
        try:
            self.h=a.selected()
            a.win.ensure_game(self.h)
            self.auto=self.move.get()
            if self.auto:
                a.win.require_control_permission(self.h)
                if not messagebox.askokcancel('시험 이동','화면 중앙에 붉은 영역이 있으면 WASD를 짧게 누릅니다. 전투 여부·장애물은 확인하지 못합니다. 직접 전투 중에만 켜고 채팅 전 F10으로 멈추세요.',parent=self.box):return
            self.option.state(['disabled'])
            self.judge=Judge();self.started=False;self.cool=0
            self.box.attributes('-topmost',True)
        except Exception as e:self.status.config(text=str(e));return
        self.live=True;self.paused=True;self.last=False
        self.t=time.monotonic();self.next=0
        self.status.config(text='게임 창으로 돌아가면 자동 시작')
        self.btn.config(text='분석 대기')
        self.tick()
    def pause(self):
        if self.live and not self.started:self.started=True
        if self.live and not self.paused:
            self.paused=True
            self.judge=Judge();self.hint.config(text="멈춤")
            self.refresh()
            self.status.config(text='일시정지 · 게임에서 F10 재개')
            self.btn.config(text='일시정지')
    def tick(self):
        from PIL import ImageGrab
        win=self.app.win
        try:
            if not win.active(self.h):
                if self.started:self.pause()
            else:
                down=lambda code:bool(win.u.GetAsyncKeyState(code)&0x8000)
                hot=down(121)
                if not self.started:
                    self.started=True;self.paused=False;self.btn.config(text='● 분석 중')
                if down(13):self.pause()
                elif hot and not self.last:
                    if self.paused:
                        win.ensure_game(self.h)
                        self.paused=False;self.btn.config(text='● 분석 중')
                    else:self.pause()
                self.last=hot
                if not self.paused:
                    ms=int((time.monotonic()-self.t)*1000)
                    if ms>=self.next:win.ensure_game(self.h)
                    x,y,w,h=win.rect(self.h)
                    if ms>=self.next:
                        r=W.RECT()
                        if not win.u.GetWindowRect(self.h,C.byref(r)):raise RuntimeError('창 위치 오류')
                        im=ImageGrab.grab(window=self.h)
                        if not win.active(self.h) or win.rect(self.h)!=(x,y,w,h):self.pause()
                        else:
                            if im.size!=(w,h):im=im.crop((x-r.left,y-r.top,x-r.left+w,y-r.top+h))
                            i=self.judge.read(im)
                            self.next=ms+160
                            self.hint.config(text='관찰 중' if i<0 else LABEL[i]+'  '+MOVE[i])
                            self.status.config(text='실시간 판단 · F10 일시정지')
                            if i>=0 and self.auto and ms>=self.cool and time.monotonic()-self.t-ms/1000<.30:
                                win.ensure_game(self.h)
                                if win.active(self.h) and not any(down(c) for c in [13,16,17,18,121,87,65,83,68]):
                                    pressed=[]
                                    try:
                                        for key in MOVE[i]:
                                            if not win.active(self.h):break
                                            win.u.keybd_event(ord(key),0,0,0);pressed.append(ord(key))
                                        for _ in range(12):
                                            if not win.active(self.h) or down(121) or down(13):
                                                self.pause();self.last=True;break
                                            time.sleep(.01)
                                    finally:
                                        for key in pressed:win.u.keybd_event(key,0,2,0)
                                    self.cool=ms+1200
                                    self.judge=Judge()
            self.job=self.app.root.after(15,self.tick)
        except Exception as e:
            self.stop();self.status.config(text='중지 · '+str(e)[:60])
    def stop(self):
        if not self.live:return
        self.live=False
        if self.job:self.app.root.after_cancel(self.job)
        self.btn.config(text='실시간 판단')
        self.option.state(['!disabled']);self.move.set(False)
        self.box.attributes('-topmost',False)
        self.hint.config(text='종료')
        self.status.config(text='화면과 입력을 저장하지 않았습니다.')
        self.refresh()
