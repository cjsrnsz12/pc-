"""Explicit, readable colors for error dialogs, including native ttk fields and rows."""
from tkinter import ttk, font
from christmas import season_color


def error_palette(day=None):
    return {name:season_color(color,day) for name,color in {
        'surface':'#101929', 'field':'#263550', 'text':'#edf2ff',
        'disabled':'#182237', 'muted':'#9caccc', 'selected':'#354e73',
        'border':'#455577', 'focus':'#7cecc8',
    }.items()}


def configure_error_styles(master):
    colors=error_palette();style=ttk.Style(master)
    style.configure('Error.TEntry',foreground=colors['text'],fieldbackground=colors['field'],
                    insertcolor=colors['text'],background=colors['field'],padding=7,
                    selectbackground=colors['selected'],selectforeground=colors['text'])
    style.map('Error.TEntry',foreground=[('disabled',colors['muted']),('!disabled',colors['text'])],
              fieldbackground=[('disabled',colors['disabled']),('!disabled',colors['field'])],
              bordercolor=[('focus',colors['focus']),('!focus',colors['border'])],
              selectbackground=[('!disabled',colors['selected'])],selectforeground=[('!disabled',colors['text'])])
    row_height=max(30,font.Font(master,font=style.lookup('Error.Treeview','font') or 'TkDefaultFont').metrics('linespace')+10)
    style.configure('Error.Treeview',background=colors['surface'],fieldbackground=colors['surface'],
                    foreground=colors['text'],rowheight=row_height,borderwidth=0)
    style.map('Error.Treeview',background=[('selected',colors['selected']),('!selected',colors['surface'])],
              foreground=[('disabled',colors['muted']),('!disabled',colors['text'])])
    style.configure('Error.Treeview.Heading',background=colors['field'],foreground=colors['text'],
                    padding=(8,8),font=('맑은 고딕',10,'bold'),relief='flat')
    style.map('Error.Treeview.Heading',background=[('active',colors['selected']),('!active',colors['field'])],
              foreground=[('!disabled',colors['text'])])
    return colors
