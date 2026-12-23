"""Keep dialogs inside the current monitor's usable desktop, including their title bar."""
import ctypes as C
from ctypes import wintypes as W


def fit_dialog(app,dialog,preferred=(700,700),minimum=(520,440)):
    dialog.update_idletasks()
    try:
        hwnd=app.win.u.GetAncestor(dialog.winfo_id(),2)
        outer,client=W.RECT(),W.RECT()
        app.win.u.GetWindowRect(hwnd,C.byref(outer));app.win.u.GetClientRect(hwnd,C.byref(client))
        frame_w=max(0,outer.right-outer.left-client.right);frame_h=max(0,outer.bottom-outer.top-client.bottom)
        parent=app.win.u.GetAncestor(app.root.winfo_id(),2)
        _,work=app.win.monitor_info(parent)
    except Exception:
        work=(0,0,dialog.winfo_screenwidth(),dialog.winfo_screenheight());frame_w,frame_h=16,40
    width=min(preferred[0],max(300,work[2]-work[0]-frame_w-24))
    dialog._work_bottom=work[3]-12
    dialog._frame_height=frame_h
    dialog._usable_height=max(240,work[3]-work[1]-frame_h-24)
    height=min(preferred[1],max(240,work[3]-work[1]-frame_h-24))
    dialog.minsize(min(minimum[0],width),min(minimum[1],height))
    x=max(work[0]+12,min(app.root.winfo_rootx()+24,work[2]-width-frame_w-12))
    y=max(work[1]+12,min(app.root.winfo_rooty()+24,work[3]-height-frame_h-12))
    dialog.geometry(f'{width}x{height}+{x}+{y}')


def flow_rows(widths, available, gap=8, max_columns=2):
    """Lay out whole labels/buttons without forcing more columns than can fit."""
    result=[];row=column=used=0
    # Equal-width action cells use the widest label in every column.
    cell=max(widths,default=0)
    for width in widths:
        if column and (column>=max_columns or used+cell+gap>available):
            row+=1;column=used=0
        result.append((row,column))
        used+=cell+gap;column+=1
    return result


def keep_dialog_readable(dialog,needed,minimum=440):
    limit=getattr(dialog,'_usable_height',dialog.winfo_screenheight()-80)
    width,previous=dialog.minsize()
    needed=min(limit,max(minimum,needed))
    if needed!=previous:dialog.minsize(width,needed)
    height=min(limit,max(needed,dialog.winfo_height()))
    y=min(dialog.winfo_y(),getattr(dialog,'_work_bottom',dialog.winfo_screenheight()-12)
          -height-getattr(dialog,'_frame_height',40))
    if height!=dialog.winfo_height() or y!=dialog.winfo_y():
        dialog.geometry(f'{dialog.winfo_width()}x{height}{dialog.winfo_x():+d}{y:+d}')
