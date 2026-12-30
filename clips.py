"""Short event clips only. No disk writes for ordinary play."""
from collections import deque
import io, csv, json, shutil, uuid,time,os,re
from pathlib import Path
LIMIT=500_000_000

def prune(base,needed,limit=LIMIT):
    if needed>limit:raise OSError('저장 한도 초과')
    sizes=[]
    for p in base.glob('session-auto-*'):
        if not re.fullmatch(r'session-auto-\d{13}-[0-9a-f]{10}',p.name) or p.is_symlink() or getattr(p,'is_junction',lambda:False)() or not p.is_dir():continue
        files=list(p.iterdir())
        if any(not re.fullmatch(r'(?:\d+\.jpg|actions\.csv|summary\.json)',f.name) or not f.is_file() or f.is_symlink() for f in files):continue
        sizes.append((p,sum(f.stat().st_size for f in files)))
    total=sum(n for _,n in sizes)
    for p,n in sorted(sizes):
        if total+needed<=limit:break
        shutil.rmtree(p);total-=n

class Buffer:
    def __init__(self,base):
        self.base=base
        self.frames=deque(maxlen=16);self.actions=deque(maxlen=500)
        self.prev=None;self.red=0;self.until=None;self.last=None;self.cool=0
    def sample(self,t,keys,x,y):
        self.actions.append((t,' '.join(keys),x,y))
    def image(self,t,im):
        if self.until is not None and t>self.until:self.flush()
        while self.frames and self.until is None and self.frames[0][0]<t-3000:self.frames.popleft()
        thumb=list(im.resize((64,48)).convert('RGB').getdata())
        area=[p for i,p in enumerate(thumb) if 8<=i//64<38 and 5<=i%64<59]
        red=sum(r>94 and r>g*1.42 and r>b*1.18 for r,g,b in area)
        diff=0 if self.prev is None else sum(sum(abs(a-b) for a,b in zip(u,v)) for u,v in zip(area,self.prev))/(3*len(area))
        trigger=self.prev is not None and ((red>=46 and red-self.red>=22) or diff>=39)
        self.prev=area;self.red=red
        if trigger and self.until is None and t>=self.cool:
            self.until=t+3000;self.cool=t+11000;self.reason='red' if red>=46 else 'scene'
        if self.last is not None and self.until!=t+3000 and abs(red-self.last_red)<22 and sum(sum(abs(a-b) for a,b in zip(u,v)) for u,v in zip(area,self.last))<len(area)*3*5 and self.frames:return
        self.last=area;self.last_red=red
        size=im.size;im.thumbnail((640,640))
        stream=io.BytesIO();im.convert('RGB').save(stream,'JPEG',quality=56)
        self.frames.append((t,stream.getvalue(),size))
    def flush(self):
        if self.until is not None and self.frames:
            begin=self.until-6000
            frames={t:(data,size) for t,data,size in self.frames if begin<=t<=self.until}
            rows=[row for row in self.actions if begin<=row[0]<=self.until]
            if frames:
                text=io.StringIO(newline='');w=csv.writer(text);w.writerow(['ms','held','x','y','frame'])
                prev=set();counts={}
                for t,k,x,y in rows:
                    now=set(k.split())
                    for key in now-prev:counts[key]=counts.get(key,0)+1
                    prev=now
                    w.writerow([t,k,x,y,f'{t}.jpg' if t in frames else ''])
                files={f'{t}.jpg':data for t,(data,size) in frames.items()}
                files['actions.csv']=text.getvalue().encode()
                files['summary.json']=json.dumps(dict(trigger_ms=self.until-3000,reason=self.reason,frames=len(frames),presses=counts,original_sizes={t:s for t,(_,s) in frames.items()})).encode()
                prune(self.base,sum(map(len,files.values())))
                d=self.base/('session-auto-'+str(int(time.time()*1000))+'-'+uuid.uuid4().hex[:10]);d.mkdir()
                for name,data in files.items():(d/name).write_bytes(data)
        self.frames.clear();self.actions.clear();self.prev=self.last=self.until=None
