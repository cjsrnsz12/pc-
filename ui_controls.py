from christmas import season_color
"""Dark controls with a drawn check mark and short, event-driven transitions."""
import itertools
import time
import tkinter as tk
from tkinter import ttk
from PIL import Image,ImageDraw,ImageTk

BG=season_color('#0c1220');TEXT=season_color('#edf2ff');ACCENT=season_color('#51dfb0')
_IDS=itertools.count()


def blend(a,b,t):
    a=tuple(int(a[i:i+2],16) for i in (1,3,5));b=tuple(int(b[i:i+2],16) for i in (1,3,5))
    return '#'+''.join(f'{round(x+(y-x)*t):02x}' for x,y in zip(a,b))


def cat_button_image(fill,edge,size=(84,46)):
    """Nine-slice background: fixed ears/corners, a stretchable text area."""
    scale=4;w,h=size
    image=Image.new('RGBA',(w*scale,h*scale));d=ImageDraw.Draw(image)
    def points(items):return [(round(x*scale),round(y*scale)) for x,y in items]
    for ear in ([(6,20),(8,2),(28,14)],[(w-28,14),(w-8,2),(w-6,20)]):
        d.polygon(points(ear),fill=fill)
        d.line(points(ear),fill=edge,width=scale,joint='curve')
    d.rounded_rectangle((2*scale,12*scale,(w-2)*scale,(h-2)*scale),radius=12*scale,fill=fill,outline=edge,width=scale)
    # Remove the join across the ears so the whole button reads as one head.
    for ear in ([(8,18),(10,5),(25,15)],[(w-25,15),(w-10,5),(w-8,18)]):
        d.polygon(points(ear),fill=fill)
    inner=blend(fill,edge,.55)
    d.polygon(points([(11,12),(12,8),(18,12)]),fill=inner)
    d.polygon(points([(w-18,12),(w-12,8),(w-11,12)]),fill=inner)
    for x,direction in ((6,1),(w-6,-1)):
        for y,dy in ((29,-1),(34,1)):
            d.line(points([(x,y),(x+direction*6,y+dy)]),fill=inner,width=scale)
    return image.resize(size,Image.Resampling.LANCZOS)


class SmoothCheckbutton(tk.Frame):
    def __init__(self,parent,text,variable,command=None,**kwargs):
        self.disabled=False;self.hover=0.;self.selected=float(bool(variable.get()));self.variable=variable;self.command=command
        self._job=None;self._hover_target=0.;self._select_target=self.selected
        super().__init__(parent,bg=BG,bd=0,highlightthickness=1,highlightbackground=BG,takefocus=True,**kwargs)
        scale=max(1.,float(self.tk.call('tk','scaling'))/(96/72))
        self.size=round(28*scale)
        self.icon=tk.Canvas(self,width=self.size,height=self.size,bg=BG,bd=0,highlightthickness=0)
        self.icon.pack(side='left')
        self.label=tk.Label(self,text=text,bg=BG,fg=TEXT,font=('맑은 고딕',10),bd=0,padx=5,activebackground=BG,activeforeground=TEXT)
        self.label.pack(side='left')
        self._image_id=self.icon.create_image(self.size/2,self.size/2)
        for widget in (self,self.icon,self.label):
            widget.bind('<Enter>',self._enter,add='+');widget.bind('<Leave>',self._leave,add='+')
            widget.bind('<Button-1>',self._click,add='+')
        self.bind('<space>',self._key,add='+');self.bind('<Return>',self._key,add='+')
        self.bind('<FocusIn>',lambda _:self.configure(highlightbackground=season_color('#426d8b')),add='+')
        self.bind('<FocusOut>',lambda _:self.configure(highlightbackground=BG),add='+')
        self._trace=variable.trace_add('write',lambda *_:self._animate(self._hover_target,float(bool(variable.get()))))
        self.bind('<Destroy>',self._destroy,add='+');self._draw()

    def _enter(self,_=None):
        if not self.disabled:self._animate(1.,float(bool(self.variable.get())))

    def _leave(self,event=None):
        # Ignore a leave caused by crossing between the icon and its label.
        x,y=self.winfo_pointerxy();inside=self.winfo_containing(x,y)
        if inside is not None and (inside is self or str(inside).startswith(str(self)+'.')):return
        self._animate(0.,float(bool(self.variable.get())))

    def _click(self,_=None):
        if not self.disabled:self.focus_set();self.invoke()
        return 'break'

    def _key(self,_=None):
        self.invoke();return 'break'

    def invoke(self):
        if self.disabled:return
        self.variable.set(not self.variable.get())
        if self.command:return self.command()

    def configure(self,cnf=None,**kwargs):
        if isinstance(cnf,dict):kwargs={**cnf,**kwargs};cnf=None
        state=kwargs.pop('state',None)
        if state is not None:
            self.disabled=state=='disabled'
            self.label.configure(fg=season_color('#8190aa') if self.disabled else TEXT)
            self.configure(cursor='' if self.disabled else 'hand2',takefocus=not self.disabled)
            self._animate(0. if self.disabled else self._hover_target,float(bool(self.variable.get())))
        return super().configure(cnf,**kwargs)

    config=configure

    def _animate(self,hover,selected):
        if self._job is not None:self.after_cancel(self._job);self._job=None
        self._hover_target=hover;self._select_target=selected
        start=time.monotonic();initial=(self.hover,self.selected)
        def tick():
            t=min(1.,(time.monotonic()-start)/.16);ease=1-(1-t)**3
            self.hover=initial[0]+(hover-initial[0])*ease;self.selected=initial[1]+(selected-initial[1])*ease
            self._draw()
            self._job=self.after(16,tick) if t<1 else None
        tick()

    def _draw(self):
        factor=4;s=self.size
        image=Image.new('RGB',(s*factor,s*factor),season_color(BG));draw=ImageDraw.Draw(image)
        width=s*(.63+.035*self.hover);left=(s-width)/2;right=left+width
        accent=season_color('#53657c') if self.disabled else season_color(ACCENT)
        fill=blend(season_color('#162136'),accent,self.selected*.86)
        edge=blend(season_color('#62718d'),accent,max(self.selected,self.hover*.75))
        # The toggle uses the same cat-head outline as action buttons.
        ear_top=left-s*.08;body_top=left+s*.12
        for ear in ([(left,body_top+s*.12),(left+s*.02,ear_top),(left+s*.24,body_top)],
                    [(right-s*.24,body_top),(right-s*.02,ear_top),(right,body_top+s*.12)]):
            coords=[(round(x*factor),round(y*factor)) for x,y in ear]
            draw.polygon(coords,fill=fill)
            draw.line(coords,fill=edge,width=max(1,round(1.4*factor*s/28)))
        draw.rounded_rectangle(tuple(round(v*factor) for v in (left,body_top,right,right)),radius=round(5*factor*s/28),fill=fill,outline=edge,width=max(1,round(1.4*factor*s/28)))
        # Reveal a ✓ along two connected segments; there are no crossed strokes.
        if self.selected>.001:
            points=[(s*.34,s*.50),(s*.46,s*.62),(s*.69,s*.37)]
            lengths=[((b[0]-a[0])**2+(b[1]-a[1])**2)**.5 for a,b in zip(points,points[1:])]
            remaining=sum(lengths)*self.selected;path=[points[0]]
            for a,b,length in zip(points,points[1:],lengths):
                amount=min(1.,remaining/length)
                path.append((a[0]+(b[0]-a[0])*amount,a[1]+(b[1]-a[1])*amount));remaining-=length
                if remaining<=0:break
            coords=[(round(x*factor),round(y*factor)) for x,y in path]
            stroke=max(2,round(2*factor*s/28));color=season_color('#b8c4d5') if self.disabled else season_color('#072a21')
            draw.line(coords,fill=color,width=stroke,joint='curve')
            for x,y in coords:draw.ellipse((x-stroke/2,y-stroke/2,x+stroke/2,y+stroke/2),fill=color)
        self._image=ImageTk.PhotoImage(image.resize((s,s),Image.Resampling.LANCZOS),master=self.icon)
        self.icon.itemconfigure(self._image_id,image=self._image)

    def _destroy(self,event):
        if event.widget is not self:return
        if self._job is not None:self.after_cancel(self._job);self._job=None
        self.variable.trace_remove('write',self._trace)


class ButtonTransition:
    def __init__(self,widget):
        self.widget=widget;self.styles=ttk.Style(widget);self.job=None;self.value=0.
        base=widget.cget('style') or 'TButton'
        self.base=self.styles.lookup(base,'background') or season_color('#263550')
        try:self.surface=widget.master.cget('background')
        except tk.TclError:
            parent_style=widget.master.cget('style') or widget.master.winfo_class()
            self.surface=self.styles.lookup(parent_style,'background') or BG
        self.disabled=self.styles.lookup(base,'background',('disabled',)) or season_color('#172239')
        self.target=season_color('#7cecc8') if 'Start.' in base else season_color('#354b6e')
        self.style=f'Fade{next(_IDS)}.{base}'
        # Keep ttk's native command, keyboard, focus and disabled semantics.
        self.image=ImageTk.PhotoImage(cat_button_image(self.base,season_color('#536780')),master=widget)
        self.disabled_image=ImageTk.PhotoImage(cat_button_image(self.disabled,season_color('#34425a')),master=widget)
        self.focus_image=ImageTk.PhotoImage(cat_button_image(self.base,season_color('#b7a5ff')),master=widget)
        element=f'Cat{next(_IDS)}.border'
        self.styles.element_create(element,'image',self.image,('disabled',self.disabled_image),('focus',self.focus_image),border=(30,15,30,12),sticky='nsew')
        self.styles.layout(self.style,[(element,{'sticky':'nsew','children':[('Button.padding',{'sticky':'nsew','children':[('Button.label',{'sticky':'nsew'})]})]})])
        self.styles.configure(self.style,padding=(18,15,18,9),anchor='center')
        widget.configure(style=self.style)
        widget.bind('<Enter>',lambda _:self.animate(1.),add='+')
        widget.bind('<Leave>',lambda _:self.animate(0.),add='+')
        widget.bind('<Destroy>',self.destroy,add='+');self.paint()

    def paint(self):
        color=blend(season_color(self.base),season_color(self.target),self.value)
        surface=season_color(self.surface);disabled=season_color(self.disabled)
        self.disabled_image.paste(cat_button_image(disabled,season_color("#34425a")))
        self.image.paste(cat_button_image(color,blend(season_color('#536780'),season_color('#9cebd7'),self.value)))
        self.focus_image.paste(cat_button_image(color,season_color('#b7a5ff')))
        self.styles.configure(self.style,background=surface,bordercolor=surface,lightcolor=surface,darkcolor=surface)
        self.styles.map(self.style,background=[('disabled',surface),('!disabled',surface)],
                        bordercolor=[('disabled',disabled),('!disabled',color)],lightcolor=[('!disabled',color)],darkcolor=[('!disabled',color)])

    def animate(self,target):
        if self.job is not None:self.widget.after_cancel(self.job);self.job=None
        start=time.monotonic();initial=self.value
        def tick():
            t=min(1.,(time.monotonic()-start)/.14);ease=1-(1-t)**3
            self.value=initial+(target-initial)*ease;self.paint()
            self.job=self.widget.after(16,tick) if t<1 else None
        tick()

    def destroy(self,event):
        if event.widget is self.widget and self.job is not None:self.widget.after_cancel(self.job);self.job=None


def smooth_buttons(parent):
    for child in parent.winfo_children():
        if isinstance(child,ttk.Button) and not hasattr(child,'_transition'):
            child._transition=ButtonTransition(child)
        smooth_buttons(child)


class RoundScrollbar(tk.Canvas):
    """Arrow-free vertical scrollbar with a rounded, softly highlighted thumb."""
    def __init__(self,parent,command,bg=BG,width=14):
        super().__init__(parent,width=width,bg=bg,bd=0,highlightthickness=0,takefocus=False)
        self.command=command;self.first=0.;self.last=1.;self.hover=0.;self.dragging=False;self._job=None
        self.thumb_start=6.;self.thumb_size=32.;self._drag_offset=0.
        self._track=self.create_line(7,6,7,38,fill=season_color('#19283f'),width=3,capstyle='round')
        self._thumb=self.create_line(7,6,7,38,fill=season_color('#57758e'),width=6,capstyle='round')
        self.bind('<Configure>',lambda _:self.draw())
        self.bind('<Enter>',lambda _:self.animate(1.));self.bind('<Leave>',lambda _:self.animate(0.))
        self.bind('<Button-1>',self.press);self.bind('<B1-Motion>',self.drag);self.bind('<ButtonRelease-1>',self.release)
        self.bind('<MouseWheel>',self.wheel);self.bind('<Destroy>',self.destroy_scroll)

    def set(self,first,last):
        self.first=max(0.,min(1.,float(first)));self.last=max(self.first,min(1.,float(last)));self.draw()

    def draw(self):
        h=max(20,self.winfo_height());w=max(10,self.winfo_width());track=max(1,h-12)
        fraction=self.last-self.first
        self.thumb_size=min(track,max(32,track*fraction))
        self.thumb_start=6+(track-self.thumb_size)*self.first/max(.0001,1-fraction)
        x=w/2
        self.coords(self._track,x,6,x,h-6)
        radius=3
        self.coords(self._thumb,x,self.thumb_start+radius,x,self.thumb_start+self.thumb_size-radius)
        color=blend(season_color('#57758e'),season_color('#76e5d0'),self.hover)
        self.itemconfigure(self._thumb,state='hidden' if fraction>=.999 else 'normal',fill=season_color('#b29bf4') if self.dragging else color)

    def animate(self,target):
        if self.dragging:return
        if self._job:self.after_cancel(self._job)
        initial=self.hover;start=time.monotonic()
        def tick():
            t=min(1.,(time.monotonic()-start)/.13)
            self.hover=initial+(target-initial)*(1-(1-t)**3);self.draw()
            self._job=self.after(16,tick) if t<1 else None
        tick()

    def move_to(self,top):
        fraction=self.last-self.first
        if fraction>=.999:return
        space=max(1,self.winfo_height()-12-self.thumb_size)
        position=max(0.,min(1.,(top-6)/space))*(1-fraction)
        self.command('moveto',position)

    def press(self,event):
        if self.last-self.first>=.999:return 'break'
        self.dragging=True
        if self.thumb_start<=event.y<=self.thumb_start+self.thumb_size:self._drag_offset=event.y-self.thumb_start
        else:self._drag_offset=self.thumb_size/2;self.move_to(event.y-self._drag_offset)
        self.draw();return 'break'

    def drag(self,event):
        if self.dragging:self.move_to(event.y-self._drag_offset)
        return 'break'

    def release(self,event):
        self.dragging=False
        x,y=self.winfo_pointerxy();self.animate(1. if self.winfo_containing(x,y) is self else 0.)
        self.draw();return 'break'

    def wheel(self,event):
        self.command('scroll',-int(event.delta/120),'units');return 'break'

    def destroy_scroll(self,event):
        if event.widget is self and self._job:self.after_cancel(self._job);self._job=None
