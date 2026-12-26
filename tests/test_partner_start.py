import unittest
from engine import Controller, Observation, State


class PartnerTest(unittest.TestCase):
    def test_party_transition(self):
        o = Observation('partner', {'quick_start': (400, 955)})
        for c in (Controller(), Controller(party_member=True), Controller(alone=True)):
            self.assertIsNone(c.step(o, 10))
        c = Controller(party=True)
        c.state, c.combat_latched = State.COMBAT, True
        self.assertEqual(c.step(o, 10).point, (400, 955))
        self.assertIsNone(c.step(o, 11))
        c.step(Observation('loading'), 13)
        self.assertIsNone(c.party_stage)
