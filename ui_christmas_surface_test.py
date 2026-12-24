"""Native full-window theme and restored cards/controls, without changing values."""
import christmas
import christmas_surface


def exercise_christmas_surface(app):
    surface=app.christmas_surface
    original=christmas.active;other=christmas_surface.active
    settings=(app.content.get(),app.dungeon.get(),app.difficulty.get(),app.food_kind.get(),app.completed_count.get())
    try:
        christmas.active=lambda:True;christmas_surface.active=lambda:True
        surface.apply();app.root.update_idletasks()
        assert app.root.cget('background')=='#28151e'
        assert surface.style.lookup('Card.TFrame','background')=='#173b2e'
        assert surface.style.lookup('TCombobox','fieldbackground')=='#633541'
        assert len(surface.bands)>=3
        assert app.log_box.cget('background')=='#20131b'
        christmas.active=lambda:False;christmas_surface.active=lambda:False
        surface.apply();app.root.update_idletasks()
        assert app.root.cget('background')=='#0c1220'
        assert surface.style.lookup('Card.TFrame','background')=='#162136'
        assert surface.style.lookup('TCombobox','fieldbackground')=='#263550'
        assert not surface.bands
        assert settings==(app.content.get(),app.dungeon.get(),app.difficulty.get(),app.food_kind.get(),app.completed_count.get())
        return {'full_palette':True,'card_ribbons':True,'original_restored':True,'settings_preserved':True}
    finally:
        christmas.active=original;christmas_surface.active=other;surface.apply()
