"""Tk views for a public, consent-only error archive. Network work stays off Tk."""
import queue
import threading
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from error_reports import ErrorAPI, PUBLIC_NOTICE, download_name, export_report
from ui_controls import smooth_buttons
from report_evidence import image_bytes
from error_theme import configure_error_styles, error_palette
from PIL import Image, ImageTk
import io


class ErrorViews:
    def __init__(self, app, store, api=None):
        self.app, self.store, self.api = app, store, api or ErrorAPI()
        self.prompt = None
        self.archive = None

    def dialog(self, title, size='680x560'):
        configure_error_styles(self.app.root)
        dialog = tk.Toplevel(self.app.root)
        dialog.title(title); dialog.geometry(size); dialog.minsize(500, 360)
        dialog.configure(bg='#0c1220'); dialog.transient(self.app.root)
        return dialog

    def async_work(self, dialog, work, done):
        result = queue.Queue()
        def worker():
            try: result.put((work(), None))
            except Exception: result.put((None, '연결하지 못했습니다. 인터넷 연결을 확인한 뒤 다시 시도해 주세요.'))
        threading.Thread(target=worker, daemon=True).start()
        def poll():
            if not dialog.winfo_exists() or self.app.closing: return
            try: value, error = result.get_nowait()
            except queue.Empty:
                dialog.after(100, poll); return
            done(value, error)
        dialog.after(100, poll)

    @staticmethod
    def preview(parent, text):
        frame = ttk.Frame(parent); frame.pack(fill='both', expand=True, pady=8)
        colors=error_palette()
        box = tk.Text(frame, wrap='word', bg=colors['surface'], fg=colors['text'], selectbackground=colors['selected'], selectforeground=colors['text'], inactiveselectbackground=colors['selected'], font=('맑은 고딕', 10), relief='flat', padx=12, pady=10)
        scroll = ttk.Scrollbar(frame, command=box.yview); scroll.pack(side='right', fill='y')
        box.configure(yscrollcommand=scroll.set); box.pack(fill='both', expand=True)
        box.insert('1.0', text); box.configure(state='disabled')
        return box

    def offer_pending(self):
        if self.app.closing or self.app.running or (self.prompt and self.prompt.winfo_exists()): return
        report = self.store.pending()
        if report is None: return
        dialog = self.prompt = self.dialog('오류 정보 보내기')
        dialog.grab_set()
        body = ttk.Frame(dialog, padding=18); body.pack(fill='both', expand=True)
        ttk.Label(body, text=PUBLIC_NOTICE, wraplength=590, justify='left').pack(fill='x')
        row = ttk.Frame(body); row.pack(fill='x', pady=(12, 0))
        ttk.Label(row, text='보내는 사람 닉네임').pack(side='left')
        name = tk.StringVar(value=self.store.name())
        entry = ttk.Entry(row, textvariable=name, style='Error.TEntry'); entry.pack(side='left', fill='x', expand=True, padx=10)
        ttk.Label(body, text='처음 한 번 입력하면 이 기기에 저장됩니다.', style='Muted.TLabel').pack(anchor='w', pady=4)
        photo = tk.BooleanVar(value=bool(report.get('screenshot')))
        if report.get('screenshot'):
            dialog.geometry('680x680')
            thumbnail = Image.open(io.BytesIO(image_bytes(report['screenshot']))); thumbnail.thumbnail((210, 160))
            dialog.error_photo = ImageTk.PhotoImage(thumbnail)
            ttk.Label(body, image=dialog.error_photo).pack(anchor='w')
            ttk.Checkbutton(body, text='화면 사진도 포함해 공개 전송', variable=photo).pack(anchor='w')
        else:
            ttk.Label(body, text='이 기록에는 화면 사진이 없습니다.', style='Muted.TLabel').pack(anchor='w')
        status = tk.StringVar(); ttk.Label(body, textvariable=status, wraplength=590).pack(fill='x')
        buttons = ttk.Frame(body); buttons.pack(side='bottom', fill='x', pady=(8, 0))
        sending = [False]
        def cancel():
            if sending[0]: return
            try: self.store.mark(report, 'cancelled')
            except OSError:
                status.set('기록 상태를 저장하지 못했습니다.'); return
            dialog.destroy()
            self.app.root.after(200, self.offer_pending)
        def send():
            try: saved_name = self.store.save_name(name.get())
            except (ValueError, OSError) as error:
                status.set(str(error)); return
            include_photo = photo.get()
            sending[0] = True; submit.configure(state='disabled'); dismiss.configure(state='disabled'); entry.configure(state='disabled')
            status.set('오류 정보를 보내는 중…')
            def finished(value, error):
                sending[0] = False
                if error:
                    submit.configure(state='normal'); dismiss.configure(state='normal'); entry.configure(state='normal'); status.set(error); return
                try: self.store.mark(report, 'sent')
                except OSError:
                    # Same UUID makes a later manual retry idempotent.
                    status.set('전송 완료. 기기 저장에 실패했습니다.'); dismiss.configure(state='normal'); return
                dialog.destroy(); self.app.root.after(200, self.offer_pending)
            self.async_work(dialog, lambda: self.api.submit(report, saved_name, consent=True, **({'include_screenshot':include_photo} if report.get('screenshot') else {})), finished)
        dismiss = ttk.Button(buttons, text='취소', command=cancel); dismiss.pack(side='left')
        submit = ttk.Button(buttons, text='확인 · 공개 전송', command=send); submit.pack(side='right')
        self.preview(body, f'오류: {report["stop_reason"]}\n버전: {report["app_version"]}\n발생: {report["occurred_at"]}\n\n{report["logs"]}')
        dialog.protocol('WM_DELETE_WINDOW', cancel); smooth_buttons(dialog)
        if not name.get(): entry.focus_set()

    def open_archive(self):
        if self.archive and self.archive.winfo_exists(): self.archive.lift(); return
        dialog = self.archive = self.dialog('오류 보관함', '760x600')
        body = ttk.Frame(dialog, padding=16); body.pack(fill='both', expand=True)
        ttk.Label(body, text='누구나 공개된 오류 기록을 확인하고 다운로드할 수 있습니다.', wraplength=680).pack(anchor='w')
        ttk.Label(body, text='닉네임은 사용자가 직접 입력한 이름입니다.', style='Muted.TLabel').pack(anchor='w', pady=4)
        status = tk.StringVar(value='불러오는 중…'); ttk.Label(body, textvariable=status).pack(anchor='w', pady=6)
        footer = ttk.Frame(body); footer.pack(side='bottom', fill='x', pady=(10, 0))
        controls = ttk.Frame(footer); controls.pack(fill='x')
        actions = ttk.Frame(footer); actions.pack(fill='x', pady=(8, 0))
        list_frame = ttk.Frame(body); list_frame.pack(fill='both', expand=True)
        table = ttk.Treeview(list_frame, columns=('name', 'platform', 'reason'), show='headings', selectmode='browse', style='Error.Treeview')
        for key, label, width in [('name', '닉네임', 130), ('platform', '기기 / 버전', 120), ('reason', '오류 내용', 360)]:
            table.heading(key, text=label); table.column(key, width=width, minwidth=70)
        scroll = ttk.Scrollbar(list_frame, command=table.yview); scroll.pack(side='right', fill='y')
        table.configure(yscrollcommand=scroll.set); table.pack(fill='both', expand=True)
        state = {'offset': 0, 'total': 0, 'busy': False}
        def load(offset):
            if state['busy']: return
            state['busy'] = True; status.set('불러오는 중…')
            def loaded(value, error):
                state['busy'] = False
                if error: status.set(error); return
                state.update(offset=offset, total=value.get('total', 0))
                table.delete(*table.get_children())
                for item in value.get('reports', []):
                    table.insert('', 'end', iid=item['id'], values=(item['nickname'], item['platform']+' / '+item['app_version'], item['stop_reason']))
                status.set(f'전체 {state["total"]}건 · {offset // 20 + 1}페이지' if state['total'] else '공개된 오류 기록이 없습니다.')
            self.async_work(dialog, lambda: self.api.listing(offset), loaded)
        def selected(download=False):
            if state['busy'] or not table.selection(): return
            report_id = table.selection()[0]; state['busy'] = True; status.set('기록을 불러오는 중…')
            def loaded(report, error):
                state['busy'] = False
                if error: status.set(error); return
                status.set('기록을 불러왔습니다.')
                if download:
                    destination = filedialog.asksaveasfilename(parent=dialog, title='오류 파일 다운로드', initialfile=download_name(report), defaultextension='.zip', filetypes=[('오류 파일', '*.zip')])
                    if destination:
                        try: export_report(report, destination); status.set('다운로드 완료 · 닉네임이 파일에 포함되었습니다.')
                        except (OSError,ValueError): messagebox.showerror('다운로드 실패', '저장 위치를 확인해 주세요.', parent=dialog)
                else:
                    detail = self.dialog('오류 상세')
                    pane = ttk.Frame(detail, padding=16); pane.pack(fill='both', expand=True)
                    self.preview(pane, '\n'.join(f'{k}: {report.get(k, "")}' for k in ('nickname', 'platform', 'app_version', 'occurred_at', 'stop_reason', 'logs')))
            self.async_work(dialog, lambda: self.api.read(report_id), loaded)
        ttk.Button(controls, text='이전', command=lambda: load(max(0, state['offset']-20))).pack(side='left')
        ttk.Button(controls, text='다음', command=lambda: load(state['offset']+20) if state['offset']+20 < state['total'] else None).pack(side='left', padx=6)
        ttk.Button(controls, text='새로고침', command=lambda: load(state['offset'])).pack(side='left')
        ttk.Button(actions, text='다운로드', command=lambda: selected(True)).pack(side='right')
        ttk.Button(actions, text='상세 보기', command=selected).pack(side='right', padx=6)
        table.bind('<Double-1>', lambda _: selected()); smooth_buttons(dialog); load(0)
