from policy import WEIGHTS
import math
VECTORS=((0,-1),(1,-1),(1,0),(1,1),(0,1),(-1,1),(-1,0),(-1,-1))
KEYS=('W','WD','D','SD','S','SA','A','WA')
LABEL=('↑','↗','→','↘','↓','↙','←','↖')
def propose(mask):
    def density(x,y):
        return sum(mask[(20+y+j)*41+20+x+i] for i in range(-2,3) for j in range(-2,3))/25
    if density(0,0)<.24 or sum(mask)>1250:return -1
    best=-1;score=-100
    for i,(x,y) in enumerate(VECTORS):
        k=math.hypot(x,y)
        f=[density(round(x*d/k),round(y*d/k)) for d in (3,6,9,12,15)]
        if f[3]>.12 or f[4]>.28 or max(f[1:3])>.88:continue
        q=sum(a*b for a,b in zip(f,WEIGHTS))
        if q>score:best=i;score=q
    return best
class Judge:
    prev=-1
    def read(self,im):
        w,h=im.size;r=int(min(w,h)*.32)
        tile=im.crop((w//2-r,h//2-r,w//2+r,h//2+r)).convert('RGB').resize((41,41))
        i=propose([a>94 and a>b*1.42 and a>c*1.18 for a,b,c in tile.getdata()])
        out=i if self.prev==i else -1
        self.prev=i
        return out

class BattleGuide:
    def __init__(self):
        self.judge=Judge()
        self.last=None
        self.cool=0
    def evaluate(self,frame,now,eligible):
        if not eligible or now<self.cool:
            self.last=None;self.judge.prev=-1;return -1
        if self.last is None or now-self.last>1.25:self.judge.prev=-1
        self.last=now
        return self.judge.read(frame)
    def move(self,i,win,hwnd,stop,now):
        if i<0 or stop.is_set() or not win.active(hwnd):return False
        win.ensure_game(hwnd)
        if any(win.u.GetAsyncKeyState(k)&0x8000 for k in (13,16,17,18,87,65,83,68,120)):return False
        held=[]
        try:
            for key in KEYS[i]:
                if stop.is_set() or not win.active(hwnd):return False
                win.u.keybd_event(ord(key),0,0,0);held.append(ord(key))
            for _ in range(12):
                if stop.wait(.01) or not win.active(hwnd):break
        finally:
            for key in reversed(held):win.u.keybd_event(key,0,2,0)
            self.cool=now+1.4;self.judge.prev=-1
        return True
