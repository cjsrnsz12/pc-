"""Game-launcher accents, an animated header and the application icon."""
import math
import sys
from pathlib import Path
from functools import lru_cache
import time
import tkinter as tk
from PIL import Image,ImageDraw,ImageTk
from ui_controls import blend
from branding import APP_NAME,TAGLINE
from christmas import active as christmas_active


@lru_cache(maxsize=8)
def app_icon(size=256):
    base=Path(getattr(sys,'_MEIPASS',Path(__file__).resolve().parent))
    with Image.open(base/'nyacro_icon.png') as original:
        image=original.convert('RGBA')
    return image.resize((size,size),Image.Resampling.LANCZOS)


class LauncherHeader(tk.Canvas):
    def __init__(self,parent,version):
        super().__init__(parent,height=116,bg='#11182b',bd=0,highlightthickness=0)
        self.version=version;self._resize_job=None;self._tick_job=None;self._phase=time.monotonic();self._width=700
        self._christmas=christmas_active();self._date_checked=0.
        self.bind('<Configure>',self.schedule);self.bind('<Destroy>',self.destroyed)
        self._tick_job=self.after(40,self.animate)

    def schedule(self,event):
        if self._resize_job:self.after_cancel(self._resize_job)
        self._width=max(400,event.width);self._resize_job=self.after(50,self.paint)

    def paint(self):
        self._resize_job=None;self._last_offset=0.;self.delete('all');w=self._width;h=152 if self._christmas else 116
        self.configure(height=h)
        image=Image.new('RGB',(w,h));d=ImageDraw.Draw(image)
        for x in range(w):
            t=x/max(1,w-1)
            color=blend('#64232f','#123e32',t) if self._christmas else blend('#282342','#122c37',t)
            d.line((x,0,x,h),fill=color)
        d.line((0,h-2,w,h-2),fill='#e4c47a' if self._christmas else '#5b51a5',width=2)
        for x in range(w-230,w+60,52):d.line((x,0,x-100,h),fill='#343255',width=1)
        self._background=ImageTk.PhotoImage(image,master=self)
        self.create_image(0,0,anchor='nw',image=self._background)
        self.create_text(24,19,anchor='w',text='NYACRO  /  MERRY CHRISTMAS' if self._christmas else 'NYACRO  /  PLAY COMPANION',font=('맑은 고딕',8,'bold'),fill='#f2d798' if self._christmas else '#b4a6e4')
        self.create_text(22,53,anchor='w',text=APP_NAME,font=('맑은 고딕',28,'bold'),fill='#f3f6ff')
        self.create_text(24,91,anchor='w',text='메리 크리스마스! 따뜻한 하루 보내세요.' if self._christmas else TAGLINE,font=('맑은 고딕',10),fill='#fff0d6' if self._christmas else '#bdcbe1')
        self.create_rectangle(w-154,78,w-20,103,fill='#1f334d',outline='#42628b')
        self.create_text(w-87,91,text='PC  •  v'+self.version,font=('맑은 고딕',9,'bold'),fill='#8ef3d4')
        self._orb_x=w-86
        self._cat=ImageTk.PhotoImage(app_icon(64),master=self)
        self.create_image(w-86,37,image=self._cat,tags='orb')
        if self._christmas:
            self.create_polygon(w-112,24,w-87,2,w-61,25,fill='#d94d58',outline='#f1c6b0',tags='orb')
            self.create_line(w-112,24,w-60,25,fill='#fff4e7',width=6,tags='orb')
            self.create_oval(w-92,1,w-83,10,fill='#fff4e7',outline='',tags='orb')
            self.ornaments(w)
        self._stars=[]
        for i in range(12 if self._christmas else 5):
            x=(i*67+11)%w if self._christmas else w-225+i*43;y=18+(i*19)%52
            ident=self.create_oval(x,y,x+2,y+2,fill='#fff4e7' if self._christmas else '#96c6d4',outline='')
            self._stars.append((ident,x,y,i))

    def ornaments(self,w):
        # A separate lower strip keeps bows and gifts clear of the app's text.
        tags=('holiday','garland')
        self.create_line(8,3,w*.25,10,w*.5,3,w*.75,10,w-8,3,smooth=True,fill='#d5ad65',width=1,tags=tags)
        for i in range(14):
            x=14+i*(w-28)/13;y=4+(i%3)*2
            self.create_oval(x-2,y,x+2,y+6,fill=('#ee6b75','#81c99b','#f4d786')[i%3],outline='',tags=tags)
        self.create_rectangle(16,119,w-16,137,fill='#9c3445',outline='#d9a876',tags=('holiday','ribbon'))
        x=w/2;y=127
        for side in (-1,1):
            self.create_polygon(x,y,x+side*26,y-14,x+side*37,y-2,x+side*26,y+12,fill='#cc5261',outline='#f4cf93',tags=('holiday','ribbon'))
            self.create_polygon(x+side*2,y+2,x+side*12,y+21,x+side*19,y+16,x+side*26,y+18,x+side*15,y,fill='#bb3b51',outline='',tags=('holiday','ribbon'))
        self.create_oval(x-6,y-7,x+6,y+7,fill='#f3ce80',outline='',tags=('holiday','ribbon'))
        for x in (35,w-35):
            self.create_line(x,112,x,122,fill='#e5c584',tags=('holiday','ornament'))
            self.create_oval(x-7,121,x+7,135,fill='#e5bc71',outline='#fff0c4',tags=('holiday','ornament'))
        x=79
        self.create_rectangle(x-3,141,x+3,150,fill='#c4905c',outline='',tags=('holiday','tree'))
        for y,half in ((122,9),(131,13),(140,17)):
            self.create_polygon(x,y-13,x-half,y+5,x+half,y+5,fill='#2d8054',outline='#8fcb97',tags=('holiday','tree'))
        self.create_text(x,109,text='★',fill='#ffe09a',font=('맑은 고딕',10),tags=('holiday','tree'))
        for i in range(3):
            x=w-121+i*23;y=142
            self.create_rectangle(x,y-19,x+18,y,fill=('#dc6471','#388967','#dba85c')[i],outline='#f2d2a3',tags=('holiday','gift'))
            self.create_line(x+9,y-19,x+9,y,fill='#fff0c5',width=2,tags=('holiday','gift'))
            self.create_line(x,y-12,x+18,y-12,fill='#fff0c5',width=2,tags=('holiday','gift'))

    def animate(self):
        now=time.monotonic()
        if now-self._date_checked>=1:
            self._date_checked=now;season=christmas_active()
            if season!=self._christmas:
                self._christmas=season;self.paint()
        if self.winfo_viewable() and hasattr(self,'_stars'):
            t=time.monotonic()-self._phase
            offset=math.sin(t*.9)*2.7
            for item in self.find_withtag('orb'):
                # The group shifts only a few pixels without changing the layout.
                previous=getattr(self,'_last_offset',0.)
                self.move(item,0,offset-previous)
            self._last_offset=offset
            for ident,x,y,i in self._stars:
                dy=((t*10+i*9)%80)-y if self._christmas else math.sin(t*.7+i)*3
                self.coords(ident,x,y+dy,x+2,y+dy+2)
        self._tick_job=self.after(33 if self.winfo_viewable() else 250,self.animate)

    def destroyed(self,event):
        if event.widget is not self:return
        for job in (self._resize_job,self._tick_job):
            if job:self.after_cancel(job)
