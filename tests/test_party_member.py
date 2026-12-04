from engine import Controller, Observation


def test_party_member_only_revives_and_uses_selected_food():
    member = Controller(party_member=True)
    for screen, points in (
        ('wipe', {'exit': (760, 110)}),
        ('mission', {'confirm': (400, 950)}),
        ('clear', {}),
        ('reward', {'retry': (500, 950)}),
        ('cutscene', {'skip': (700, 50)}),
        ('detail', {'enter': (450, 950)}),
        ('field', {'menu': (760, 60), 'potion': (280, 700)}),
    ):
        assert member.step(Observation(screen, points, still=True), 10) is None
    assert member.step(Observation('dead', {'revive': (400, 830)}), 11).key == 'revive'
    assert member.step(Observation('dead', {'revive': (400, 830)}), 12) is None
    food = Observation('combat', {'food': (200, 80)}, food=True)
    assert member.step(food, 13).key == 'food'
    assert member.step(food, 25) is None
    assert member.step(Observation('combat'), 26) is None
    assert member.step(food, 27).key == 'food'
    assert member.step(Observation('wipe', food.points, food=True), 40) is None


def test_party_member_can_eat_in_raid():
    member = Controller(party_member=True)
    assert member.step(Observation('raid_inside', {'food': (200, 80)}, food=True), 0).key == 'food'


def test_party_member_tracks_boss_entry_without_clicking_cutscene():
    from engine import State

    member = Controller(party_member=True)
    combat = Observation('combat')
    assert member.step(combat, 0) is None and member.state != State.BOSS
    intro = Observation('cutscene', {'skip': (700, 50)})
    assert member.step(intro, 1) is None
    assert member.step(combat, 2) is None and member.state == State.BOSS
    assert member.step(Observation('clear'), 3) is None
    assert member.step(combat, 4) is None and member.state != State.BOSS
