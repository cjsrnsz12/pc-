"""Native mute control and expiry visibility, with a silent backend in CI."""
import wave
import christmas_music


def exercise_christmas_music(app,base):
    panel=app.music_panel;original=christmas_music.active;enabled=panel.preference.enabled
    with wave.open(str(base/'audio/christmas_bgm.wav')) as clip:
        assert clip.getsampwidth()==2 and clip.getnchannels()==1
        assert 240<clip.getnframes()/clip.getframerate()<243
    try:
        christmas_music.active=lambda:True;panel.refresh();app.root.update_idletasks()
        assert panel.row.winfo_manager()=='pack'
        panel.button.invoke();assert panel.preference.enabled!=enabled
        panel.button.invoke();assert panel.preference.enabled==enabled
        panel.preference.save(True);app.root.iconify();app.root.update();panel.refresh()
        assert panel.policy.playing
        app.root.deiconify();app.root.update()
        christmas_music.active=lambda:False;panel.refresh();app.root.update_idletasks()
        assert not panel.row.winfo_manager() and not panel.policy.playing
        return {'uploaded_track_valid':True,'mute_toggle_saved':True,'expiry_hides_and_stops':True,'background_continues':True}
    finally:
        panel.preference.save(enabled);christmas_music.active=original;panel.refresh()
