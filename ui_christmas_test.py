"""Native header switches at both date boundaries while the app remains open."""
import ui_theme


def exercise_christmas(app):
    header=app.header;original=ui_theme.christmas_active
    def refresh(active):
        if header._tick_job:header.after_cancel(header._tick_job)
        ui_theme.christmas_active=lambda:active
        header._date_checked=0.;header.animate();app.root.update_idletasks()
    def texts():return [header.itemcget(i,'text') for i in header.find_all() if header.type(i)=='text']
    try:
        refresh(True)
        assert any('MERRY CHRISTMAS' in t for t in texts()) and len(header._stars)==12
        for tag in ('ribbon','garland','ornament','gift','tree'):assert header.find_withtag(tag),tag
        refresh(False)
        assert not any('MERRY CHRISTMAS' in t for t in texts()) and len(header._stars)==5
        assert not header.find_withtag('holiday') and int(header.cget('height'))==116
        return {'christmas_visible':True,'automatic_restore':True}
    finally:
        refresh(original());ui_theme.christmas_active=original
