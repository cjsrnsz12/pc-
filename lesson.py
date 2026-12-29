import os,time,ctypes as C,ctypes.wintypes as W,shutil,csv,json,uuid
from tkinter import ttk,messagebox
from pathlib import Path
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
        self.btn=ttk.Button(header,text='학습 녹화',command=self.show)
        self.btn.pack(side='right',padx=5)
        self.job=None
    def show(self):
        import tkinter as tk
        if getattr(self,'box',None) and self.box.winfo_exists():
            self.box.lift();return
        self.base.mkdir(parents=True,exist_ok=True)
        b=self.box=tk.Toplevel(self.app.root)
        b.title('냐크로  |  학습 녹화')
        ttk.Label(b,text='게임 창만 기록 · 외부 전송 없음\n게임으로 돌아가 F10 시작/재개 · Enter 또는 창 전환 시 일시정지\n채팅·개인정보 입력 전에는 반드시 정지하세요.\nWASD, 1~6, F1, Space, 좌우 클릭 및 드래그 위치를 기록합니다.',padding=14).pack()
        self.status=ttk.Label(b,text='녹화 대기',padding=6);self.status.pack()
        row=ttk.Frame(b);row.pack()
        for label,fn in [('녹화 준비',self.arm),('일시정지',self.pause),('종료 및 분석',self.stop)]:
            ttk.Button(row,text=label,command=fn).pack(side='left')
        self.list=tk.Listbox(b,width=52,height=6)
        self.list.pack(pady=10)
        self.refresh()
        row=ttk.Frame(b);row.pack(pady=8)
        for label,op in [('기록 보기','open'),('ZIP 내보내기','zip'),('삭제','delete')]:
            ttk.Button(row,text=label,command=lambda k=op:self.manage(k)).pack(side='left')
        b.protocol('WM_DELETE_WINDOW',lambda:(self.stop(),b.destroy()))
    def refresh(self):
        self.list.delete(0,'end')
        for p in sorted(self.base.glob('session-*'),reverse=True):
            if p.is_dir(): self.list.insert('end',p.name)
    def manage(self,op):
        from tkinter import filedialog
        if not self.list.curselection():return
        p=self.base/self.list.get(self.list.curselection()[0])
        if self.live and p==self.path:return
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
            self.path=self.base/(time.strftime('session-%Y%m%d-%H%M%S-')+uuid.uuid4().hex[:5])
            self.path.mkdir()
            self.f=(self.path/'actions.csv').open('w',newline='',encoding='utf8')
            self.out=csv.writer(self.f)
            self.out.writerow(['ms','held','x','y','frame'])
        except Exception as e:self.status.config(text=str(e));return
        self.live=True;self.paused=True;self.last=False
        self.t=time.monotonic();self.next=0
        self.status.config(text='게임 창에서 F10을 누르세요')
        self.btn.config(text='녹화 대기')
        self.tick()
    def pause(self):
        if self.live and not self.paused:
            self.paused=True
            self.out.writerow([int((time.monotonic()-self.t)*1000),'','','',''])
            self.f.flush()
            self.status.config(text='일시정지 · 게임에서 F10 재개')
            self.btn.config(text='일시정지')
    def tick(self):
        from PIL import ImageGrab
        win=self.app.win
        try:
            if not win.active(self.h):self.pause()
            else:
                down=lambda code:bool(win.u.GetAsyncKeyState(code)&0x8000)
                hot=down(121)
                if down(13):self.pause()
                elif hot and not self.last:
                    if self.paused:
                        win.ensure_game(self.h)
                        self.paused=False;self.btn.config(text='● 녹화 중')
                    else:self.pause()
                self.last=hot
                if not self.paused:
                    ms=int((time.monotonic()-self.t)*1000)
                    if ms>=1800000:self.stop();return
                    x,y,w,h=win.rect(self.h)
                    keys=[v for k,v in KEYS.items() if down(k)]
                    px=py=''
                    if 'Left' in keys or 'Right' in keys:
                        p=W.POINT()
                        if win.u.GetCursorPos(C.byref(p)) and x<=p.x<x+w and y<=p.y<y+h:
                            px,py=p.x-x,p.y-y
                    name=''
                    if ms>=self.next:
                        if shutil.disk_usage(self.path).free<512*1024**2:raise RuntimeError('저장 공간 부족')
                        r=W.RECT()
                        if not win.u.GetWindowRect(self.h,C.byref(r)):raise RuntimeError('창 위치 오류')
                        im=ImageGrab.grab(window=self.h)
                        if not win.active(self.h) or win.rect(self.h)!=(x,y,w,h):self.pause()
                        else:
                            if im.size!=(w,h):im=im.crop((x-r.left,y-r.top,x-r.left+w,y-r.top+h))
                            name=f'{ms:09}.jpg'
                            im.save(self.path/name,quality=82)
                            self.next=ms+125
                            self.status.config(text=f'● 녹화 중  {ms//1000}초 · F10 일시정지')
                            self.f.flush()
                    if not self.paused:self.out.writerow([ms,' '.join(keys),px,py,name])
            self.job=self.app.root.after(15,self.tick)
        except Exception as e:
            self.stop();self.status.config(text='중지 · '+str(e)[:60])
    def stop(self):
        if not self.live:return
        self.live=False
        if self.job:self.app.root.after_cancel(self.job)
        self.btn.config(text='학습 녹화')
        try:
            self.f.close()
            info=summarize(self.path)
            self.status.config(text=f"저장 완료 · 화면 {info['frames']}장 · 입력 {sum(info['presses'].values())}회")
        except Exception as e:self.status.config(text=str(e)[:60])
        self.refresh()
