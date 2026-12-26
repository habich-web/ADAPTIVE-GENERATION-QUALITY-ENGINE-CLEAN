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

    def test_v1_identity_backwards_compatible(self):
        self.assertEqual(replay_identity(self.m),
                         "56b148233f42f4abfb13dc0c32621568557f02a2a435d709d65daa917337fd58")
        from replay_manifest import describe_replay
        self.assertFalse(describe_replay(self.m)["settings_bound"])

    def test_v2_settings_digest_binds_identity(self):
        from replay_manifest import describe_replay
        v2 = dict(self.m, version=2, settings_sha256="b"*64, environment=None)
        result = describe_replay(v2)
        self.assertEqual(result["scope"], "simulation-input-only")
        self.assertTrue(result["settings_bound"])
        self.assertFalse(result["replay_verified"])
        self.assertFalse(result["promotion_authorized"])
        self.assertNotEqual(result["identity"], replay_identity(dict(v2, settings_sha256="c"*64)))
        for invalid in ("", "b"*63, "G"*64, True, {"token": "not allowed"}):
            self.assertIsNone(replay_identity(dict(v2, settings_sha256=invalid)))

    def test_v2_environment_dependent_classification(self):
        from replay_manifest import describe_replay
        for factory, failure, backend in (("fps", "renderer", "opengl"),
                                          ("platform", "browser", "chromium")):
            env = dict(backend=backend, version="123.0.1", viewport=[1280,720],
                       device_sha256=None)
            m = dict(self.m, version=2, factory=factory, failure=failure,
                     settings_sha256="b"*64, environment=env)
            result = describe_replay(m)
            self.assertEqual(result["scope"], "environment-dependent")
            self.assertEqual(result["status"], "NOT_VERIFIED")
            self.assertFalse(result["replay_verified"])
            self.assertFalse(result["promotion_authorized"])
            self.assertNotEqual(result["identity"], replay_identity(dict(m, environment=dict(env, viewport=[640,480]))))
            self.assertEqual(result["identity"], replay_identity(dict(m, environment=dict(reversed(list(env.items()))))))
            for invalid in (None, dict(env, backend="unknown"), dict(env, version="free text"),
                            dict(env, viewport=[True,720]), dict(env, viewport=[0,720]),
                            dict(env, viewport=[1280,16385]), dict(env, device_sha256="raw device name"),
                            dict(env, token="not allowed")):
                self.assertIsNone(replay_identity(dict(m, environment=invalid)))
            self.assertIsNone(replay_identity(dict(m, failure="simulation")))
            self.assertIsNone(replay_identity(dict(m, failure="browser" if factory=="fps" else "renderer")))
            self.assertIsNone(replay_identity(dict(m, environment=None)))

if __name__ == "__main__":
    unittest.main()
