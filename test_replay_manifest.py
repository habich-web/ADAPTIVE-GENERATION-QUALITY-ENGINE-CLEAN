import copy
import unittest
from replay_manifest import replay_identity

class ReplayManifestTests(unittest.TestCase):
    def setUp(self):
        self.m = dict(version=1, factory="fps", head="a"*40, seed=42,
                      events=[dict(frame=0, action="jump", pressed=True)], failure="collision")

    def test_stable_identity(self):
        self.assertEqual(len(replay_identity(self.m)), 64)
        self.assertEqual(replay_identity(self.m), replay_identity(dict(reversed(list(self.m.items())))))
        changed = copy.deepcopy(self.m)
        changed["seed"] += 1
        self.assertNotEqual(replay_identity(self.m), replay_identity(changed))

    def test_event_order_changes_identity(self):
        first = dict(frame=1, action="jump", pressed=True)
        second = dict(frame=1, action="fire", pressed=True)
        a = replay_identity(dict(self.m, events=[first, second]))
        b = replay_identity(dict(self.m, events=[second, first]))
        self.assertIsNotNone(a)
        self.assertIsNotNone(b)
        self.assertNotEqual(a, b)

    def test_invalid_button_transitions(self):
        event = self.m["events"][0]
        self.assertIsNone(replay_identity(dict(self.m, events=[event, event])))
        self.assertIsNone(replay_identity(dict(self.m, events=[dict(event, pressed=False)])))

    def test_event_boundaries(self):
        for frame in (0, 216000):
            self.assertIsNotNone(replay_identity(dict(self.m, events=[dict(frame=frame, action="jump", pressed=True)])))
        for frame in (-1, 216001, True, 1.0):
            self.assertIsNone(replay_identity(dict(self.m, events=[dict(frame=frame, action="jump", pressed=True)])))
        self.assertIsNone(replay_identity(dict(self.m, events=[dict(frame=0, action="unknown", pressed=True)])))
        self.assertIsNone(replay_identity(dict(self.m, events=[dict(frame=0, action="jump", pressed=True, extra="x")])))
        self.assertIsNotNone(replay_identity(dict(self.m, events=[dict(frame=i, action="jump", pressed=i % 2 == 0) for i in range(10000)])))

    def test_reject_invalid_fields(self):
        for key, value in [("version", True), ("seed", -1), ("seed", 1.0), ("head", "bad"),
                           ("factory", []), ("failure", "arbitrary text"), ("events", [None]),
                           ("events", [self.m["events"][0]] * 10001)]:
            with self.subTest(key=key):
                self.assertIsNone(replay_identity(dict(self.m, **{key: value})))
        self.assertIsNone(replay_identity(dict(self.m, token="not allowed")))
        self.assertIsNone(replay_identity(dict(self.m, events=[dict(frame=1, action="jump", pressed=1)])))
        self.assertIsNone(replay_identity(dict(self.m, events=[dict(frame=2, action="jump", pressed=True), self.m["events"][0]])))

if __name__ == "__main__":
    unittest.main()
