"""Compact update decision window; long release notes live in a separate view."""
import tkinter as tk
from tkinter import ttk
from version import VERSION
from ui_controls import smooth_buttons
from dialog_layout import fit_dialog, flow_rows, keep_dialog_readable


class UpdatePrompt:
    def __init__(self,app,release=None):
        self.app=app;self.release=None;self.closed=False
        self.dialog=tk.Toplevel(app.root);self.dialog.title('새 버전 업데이트');self.dialog.configure(bg='#0c1220');self.dialog.transient(app.root)
        self.dialog.protocol('WM_DELETE_WINDOW',self.close)
        frame=self.frame=ttk.Frame(self.dialog,padding=22);frame.place(x=0,y=0,relwidth=1,relheight=1)
        self.footer=ttk.Frame(frame);self.footer.pack(side='bottom',fill='x',pady=(16,0))
        self.primary=ttk.Button(self.footer,text='지금 업데이트',style='Start.TButton',state='disabled',command=self.install)
        self.details=ttk.Button(self.footer,text='업데이트 내용',state='disabled',command=self.open_details)
        self.center_button=ttk.Button(self.footer,text='다운로드 센터',command=self.app.open_download_center)
        self.later=ttk.Button(self.footer,text='나중에',command=self.close)
        self.action_buttons=[self.primary,self.details,self.center_button,self.later]
        self._layout_job=None
        self.heading=ttk.Label(frame,text='새 버전 확인 중…',font=('맑은 고딕',19,'bold'));self.heading.pack(anchor='w',pady=(0,10))
        self.version=ttk.Label(frame,text='최신 버전 정보를 확인하고 있습니다.',foreground='#79b8ff');self.version.pack(fill='x')
        self.status=tk.StringVar(value='새 버전이 있으면 이 창에서 바로 업데이트할 수 있습니다.')
        self.status_label=ttk.Label(frame,textvariable=self.status,wraplength=490);self.status_label.pack(anchor='w',pady=(15,8))
        self.hint_label=ttk.Label(frame,text='앱 안에서 파일을 받고 교체한 뒤 다시 실행합니다. 설정은 유지됩니다.',style='Muted.TLabel',wraplength=490);self.hint_label.pack(anchor='w')
        self.dialog.bind('<Configure>',self.wrap_body,add='+')
        smooth_buttons(self.dialog)
        for button in self.action_buttons:
            # The cat border already supplies its own insets. Avoid adding a
            # second large text margin or ttk's default nine-character width.
            button.configure(width=0)
            ttk.Style(button).configure(button.cget('style'),padding=(4,4,4,4))
        if release:self.set_release(release)
        self.show()

    def wrap_body(self,event):
        if event.widget is self.dialog:
            width=max(240,event.width-44)
            for label in (self.version,self.heading,self.status_label,self.hint_label):
                label.configure(wraplength=width,justify='left')
            for column in range(3):self.footer.columnconfigure(column,weight=0,minsize=0)
            for widget,(row,column) in zip(self.action_buttons,flow_rows([w.winfo_reqwidth() for w in self.action_buttons],width)):
                widget.grid(row=row,column=column,sticky='ew',padx=(0,8),pady=(0,6))
                self.footer.columnconfigure(column,weight=1)
            if self._layout_job is None:self._layout_job=self.dialog.after_idle(self.keep_text_visible)

    def keep_text_visible(self):
        self._layout_job=None
        if not self.closed:keep_dialog_readable(self.dialog,self.frame.winfo_reqheight(),250)

    def show(self):
        if self.closed:return
        if self.app.root.state()=='iconic':self.app.root.deiconify()
        self.dialog.deiconify();fit_dialog(self.app,self.dialog,(560,290),(460,250));self.dialog.lift()
        self.dialog.attributes('-topmost',True)
        self.app.root.after(1800,lambda:self.dialog.attributes('-topmost',False) if not self.closed else None)

    def set_loading(self):
        self.status.set('새 버전 확인 중… 잠시 기다려 주세요.');self.primary.configure(state='disabled')

    def set_release(self,release):
        if self.closed:return
        self.release=release;newer=release.get('is_new',True)
        self.heading.configure(text='새 버전으로 업데이트할까요?' if newer else '최신 버전을 사용 중입니다')
        self.version.configure(text=f"v{VERSION}  →  {release['version']}" if newer else '현재 버전 '+release['version'])
        self.status.set('지금 업데이트를 누르면 앱 안에서 다운로드·설치·재실행을 진행합니다.' if newer else '업데이트 내용에서 이번 버전의 변경 사항을 확인하세요.')
        self.primary.configure(text='지금 업데이트',state='normal' if newer else 'disabled',command=self.install)
        self.details.configure(state='normal')

    def set_check_error(self,error):
        self.status.set('확인 실패: '+str(error));self.primary.configure(text='다시 확인',state='normal',command=lambda:self.app.update_check(True))

    def set_no_release(self):
        self.heading.configure(text='새 배포 정보가 없습니다');self.primary.configure(text='다시 확인',state='normal',command=lambda:self.app.update_check(True))
        self.status.set('최신 배포 정보를 다시 확인해 주세요.')

    def install(self):
        if not self.release or not self.release.get('is_new',True):return
        self.primary.configure(state='disabled')
        self.status.set('앱 안에서 업데이트를 준비하고 있습니다…')
        self.dialog.update_idletasks()
        try:
            if self.app.update_from_prompt(self.release):self.close()
            else:
                self.primary.configure(state='normal')
                self.status.set('업데이트 창의 안내를 확인해 주세요. 실행 중이면 중지 후 진행합니다.')
        except Exception as error:
            self.primary.configure(state='normal')
            self.status.set('업데이트 시작 실패: '+str(error))
            self.app.log(str(error))

    def open_details(self):
        if self.release:self.app.show_update(self.release);self.close()

    def close(self):
        if self.closed:return
        self.closed=True
        if self._layout_job is not None:self.dialog.after_cancel(self._layout_job);self._layout_job=None
        self.dialog.destroy()
