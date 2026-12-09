"""Responsive menu polling; retain slower capture cadence during combat."""

ULTIMATE_INTERVAL = 10.0


def poll_interval(screen):
    return .07 if screen in ('menu','list','raid_menu','raid_list') else .12 if screen in ('detail','raid_detail') else .25


def click_settle(key):
    return .20 if key=='abyss' else .35 if key=='dungeon' else .65


def same_detection(previous,current):
    if previous is None or previous.screen!=current.screen:return False
    if previous.restart_entry or current.restart_entry:
        return previous.restart_entry == current.restart_entry and (previous.dungeon, previous.difficulty, previous.points) == (current.dungeon, current.difficulty, current.points)
    if current.screen == 'solo_travel':
        a, b = previous.points['wing'], current.points['wing']
        return max(abs(x-y) for x,y in zip(a,b)) <= 6
    if current.screen.startswith('depth_'):
        return previous.points == current.points
    if current.screen == 'abyss_weekend':
        return previous.points.get('confirm') == current.points.get('confirm')
    if current.screen in ('list','raid_list'):
        a=previous.points.get('dungeon');b=current.points.get('dungeon')
        return a is not None and b is not None and max(abs(x-y) for x,y in zip(a,b))<=6
    return True


class UltimateTiming:
    def __init__(self):
        self.remaining = ULTIMATE_INTERVAL
        self.last_active = None

    def reset(self):
        self.clicked()
        self.pause()

    def pause(self):
        self.last_active = None

    def ready(self, now, *, active, can_click):
        if not active:
            self.pause()
            return False

        if self.last_active is not None:
            self.remaining -= now - self.last_active
        self.last_active = now
        return can_click and self.remaining <= 0

    def clicked(self):
        self.remaining = ULTIMATE_INTERVAL
