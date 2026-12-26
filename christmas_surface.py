"""Reversible full-window event styling; never changes settings or commands."""
import tkinter as tk
from tkinter import ttk
from christmas import active,season_color

PROPERTIES=('background','foreground','fieldbackground','bordercolor','lightcolor','darkcolor','arrowcolor','selectbackground','selectforeground','troughcolor','insertbackground','insertcolor','highlightbackground')
STYLES=('.', 'TFrame','Card.TFrame','Section.Card.TLabel','Muted.Card.TLabel','TLabel','Muted.TLabel','Title.TLabel','Card.TLabel','Surface.TFrame','Big.Card.TLabel','TButton','Start.TButton','Stop.TButton','Food.Toolbutton','TCombobox','Horizontal.TProgressbar','Vertical.TScrollbar','TCheckbutton','Treeview','Heading','TEntry','Error.Treeview','Error.Treeview.Heading','Error.TEntry')


class ChristmasSurface:
    def __init__(self,app):
        self.app=app;self.root=app.root;self.style=ttk.Style(self.root);self.day=None;self.job=None;self.pending=None;self.bands={}
        self.root.bind_all('<Map>',self.schedule,add='+');self.tick()
    def walk(self,parent):
        yield parent
        try:children=parent.winfo_children()
        except (tk.TclError,KeyError):return
        for child in children:yield from self.walk(child)
    def schedule(self,event=None):
        if self.app.closing or self.pending:return
        self.pending=self.root.after_idle(self.apply)
    def apply(self,day=None):
        self.pending=None
        if self.app.closing:return
        self.day=active() if day is None else day
        for parent,canvas in list(self.bands.items()):
            try:exists=parent.winfo_exists() and canvas.winfo_exists()
            except tk.TclError:exists=False
            if not exists:self.bands.pop(parent,None)
        widgets=list(self.walk(self.root));styles=set(STYLES)
        for w in widgets:
            try:
                if isinstance(w,ttk.Widget):styles.add(w.cget('style') or w.winfo_class())
            except tk.TclError:continue
        for name in styles:
            for prop in PROPERTIES:
                try:
                    old=self.style.configure(name,prop)
                    if old:
                        new=season_color(old,self.day)
                        if str(old)!=new:self.style.configure(name,**{prop:new})
                    entries=self.style.map(name,prop)
                    if entries:
                        changed=[tuple(row[:-1])+(season_color(row[-1],self.day),) for row in entries]
                        if changed!=entries:self.style.map(name,**{prop:changed})
                except tk.TclError:pass
        for w in widgets:
            try:
                if not w.winfo_exists():continue
                if not isinstance(w,ttk.Widget):
                    options=w.keys()
                    for prop in PROPERTIES:
                        if prop in options:
                            old=w.cget(prop);new=season_color(old,self.day)
                            if str(old)!=new:w.configure(**{prop:new})
                transition=getattr(w,'_transition',None)
                if transition:transition.paint()
                if isinstance(w,ttk.Frame) and w.cget('style')=='Card.TFrame':self.band(w)
            except tk.TclError:pass
        self.root.option_add('*TCombobox*Listbox.background',season_color('#263550',self.day))
        self.root.option_add('*TCombobox*Listbox.foreground',season_color('#edf2ff',self.day))
    def band(self,parent):
        canvas=self.bands.get(parent)
        if not self.day:
            if canvas:
                try:canvas.destroy()
                except tk.TclError:pass
                self.bands.pop(parent,None)
            return
        if canvas and canvas.winfo_exists():return
        canvas=tk.Canvas(parent,height=15,bg=season_color('#162136',True),highlightthickness=0,bd=0)
        canvas.pack(fill='x',pady=(7,0));self.bands[parent]=canvas
        def draw(event):
            canvas.delete('all');w=event.width
            canvas.create_line(3,8,w-3,8,fill='#b54656',width=4)
            for x in (9,w-54):canvas.create_oval(x,5,x+5,11,fill='#e5ca80',outline='')
            x=w-25
            canvas.create_polygon(x,8,x-12,1,x-17,8,x-12,14,fill='#cf6672',outline='#edcb88')
            canvas.create_polygon(x,8,x+12,1,x+17,8,x+12,14,fill='#cf6672',outline='#edcb88')
            canvas.create_oval(x-3,4,x+3,12,fill='#f5d88a',outline='')
        canvas.bind('<Configure>',draw)
    def tick(self):
        if self.app.closing:return
        if active()!=self.day:self.apply()
        self.job=self.root.after(1000,self.tick)
    def close(self):
        for job in (self.job,self.pending):
            if job:
                try:self.root.after_cancel(job)
                except tk.TclError:pass
