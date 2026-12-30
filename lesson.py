import os,time,ctypes as C,ctypes.wintypes as W,shutil,csv,json,uuid
from tkinter import ttk,messagebox
from pathlib import Path
from clips import Buffer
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
        self.btn=ttk.Button(header,text='학습 분석',command=self.show)
        self.btn.pack(side='right',padx=5)
        self.job=None
    def show(self):
        import tkinter as tk
        if getattr(self,'box',None) and self.box.winfo_exists():
            self.box.lift();return
        self.base.mkdir(parents=True,exist_ok=True)
        b=self.box=tk.Toplevel(self.app.root)
        b.title('냐크로  |  학습 분석')
        ttk.Label(b,text='자동 분석 · 게임 창만 기록 · 외부 전송 없음\n허용 후 게임으로 돌아가면 자동 시작 · F10 일시정지/재개\n채팅·개인정보 입력 전에는 반드시 정지하세요.\nWASD, 1~6, F1, Space, 좌우 클릭 및 드래그 위치를 기록합니다.',padding=14).pack()
        self.status=ttk.Label(b,text='녹화 대기',padding=6);self.status.pack()
        row=ttk.Frame(b);row.pack()
        for label,fn in [('자동 분석 켜기',self.arm),('일시정지',self.pause),('종료',self.stop)]:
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
        self.stats.config(text=f'자동 저장 {auto}건 · 기존 기록 {self.list.size()-auto}건 · 자동 기록 한도 500MB')
    def manage(self,op):
        from tkinter import filedialog
        if not self.list.curselection():return
        p=self.base/self.list.get(self.list.curselection()[0])
        if self.live:return messagebox.showinfo("학습 분석","분석 종료 후 관리하세요.",parent=self.box)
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
            if not messagebox.askokcancel('자동 분석','선택한 게임 창에서 붉은 영역 증가·큰 화면 변화 전후 최대 3초와 지정 입력을 저장합니다. 채팅·닉네임 포함 가능. 500MB 초과 시 가장 오래된 자동 기록부터 삭제합니다. 앱 종료 시 해제됩니다.',parent=self.box):return
            self.buf=Buffer(self.base);self.started=False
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
            self.buf.flush()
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
                    keys=[v for k,v in KEYS.items() if down(k)]
                    px=py=''
                    if 'Left' in keys or 'Right' in keys:
                        p=W.POINT()
                        if win.u.GetCursorPos(C.byref(p)) and x<=p.x<x+w and y<=p.y<y+h:
                            px,py=p.x-x,p.y-y
                    self.buf.sample(ms,keys,px,py)
                    if ms>=self.next:
                        if shutil.disk_usage(self.base).free<512*1024**2:raise RuntimeError('저장 공간 부족')
                        r=W.RECT()
                        if not win.u.GetWindowRect(self.h,C.byref(r)):raise RuntimeError('창 위치 오류')
                        im=ImageGrab.grab(window=self.h)
                        if not win.active(self.h) or win.rect(self.h)!=(x,y,w,h):self.pause()
                        else:
                            if im.size!=(w,h):im=im.crop((x-r.left,y-r.top,x-r.left+w,y-r.top+h))
                            self.buf.image(ms,im)
                            self.next=ms+500
                            self.status.config(text=f'● 분석 중 {ms//1000}초 · F10 일시정지')
            self.job=self.app.root.after(15,self.tick)
        except Exception as e:
            self.stop();self.status.config(text='중지 · '+str(e)[:60])
    def stop(self):
        if not self.live:return
        self.live=False
        if self.job:self.app.root.after_cancel(self.job)
        self.btn.config(text='학습 분석')
        try:
            self.buf.flush()
            self.status.config(text='종료 · 변화가 감지된 구간만 보관합니다')
        except Exception as e:self.status.config(text=str(e)[:60])
        self.refresh()
