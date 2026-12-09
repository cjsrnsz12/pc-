from depth_mode import DepthController
from engine import Observation, State
from run_count import RunCount


def test_depth_loop_and_offering_stop():
    controller = DepthController()
    rounds = RunCount()
    steps = [
        ('depth_zone', 'zone'), ('depth_enter', 'enter'), ('cutscene', 'skip'),
        ('clear', 'clear'), ('cutscene', 'skip'), ('depth_quest', 'confirm'),
        ('reward', 'retry'), ('depth_enter', 'enter'),
    ]
    for i, (screen, key) in enumerate(steps):
        observed = Observation(screen, {key: (400, 950)})
        at = i * 3
        assert controller.step(observed, at).key == key
        rounds.observe(screen, controller)
        if screen in ('clear', 'cutscene'):
            assert controller.step(observed, at + 2.7) is None
    assert rounds.total == 1 and controller.repeats == 1
    assert controller.step(Observation('depth_no_offering'), 26) is None
    assert controller.state == State.BLOCKED and '공물' in controller.reason
    assert controller.step(Observation('depth_enter', {'enter': (400, 950)}), 30) is None


def test_depth_waits_for_verified_buttons():
    controller = DepthController()
    for screen in ('depth_detail', 'depth_quest', 'depth_reward'):
        assert controller.step(Observation(screen), 0) is None
