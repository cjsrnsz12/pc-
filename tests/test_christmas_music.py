from christmas_music import MusicPolicy,MusicPreference

class Player:
    def __init__(self):self.calls=[]
    def play(self):self.calls.append('play')
    def stop(self):self.calls.append('stop')

def test_only_day_foreground_enabled_and_no_duplicate_start():
    player=Player();p=MusicPolicy(player)
    for inputs in [(False,True,True),(True,False,True),(True,True,False)]:assert not p.update(*inputs)
    assert not player.calls
    assert p.update(True,True,True) and p.update(True,True,True)
    assert player.calls==['play']
    assert not p.update(True,False,True) and player.calls==['play','stop']
    assert p.update(True,True,True)
    assert not p.update(False,True,True) and player.calls==['play','stop','play','stop']

def test_close_stops_and_never_restarts():
    player=Player();p=MusicPolicy(player);p.update(True,True,True);p.close()
    assert not p.update(True,True,True) and player.calls==['play','stop']

def test_audio_error_does_not_spin_or_escape():
    class Broken(Player):
        def play(self):self.calls.append('play');raise OSError('no audio device')
    player=Broken();p=MusicPolicy(player)
    assert not p.update(True,True,True) and p.error
    assert not p.update(True,True,True) and player.calls==['play']

def test_muted_preference_survives_relaunch_and_date_exit(tmp_path):
    path=tmp_path/'music.json';prefs=MusicPreference(path);assert prefs.enabled
    prefs.save(False);assert not MusicPreference(path).enabled
    p=MusicPolicy(Player());p.update(False,False,prefs.enabled);p.close()
    assert not MusicPreference(path).enabled
