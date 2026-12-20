import unittest
from mission_reachability import reachable_exit

class MissionTests(unittest.TestCase):
    def test_key_detour(self):
        rooms = {"start": [], "key": ["gold"], "exit": []}
        edges = [("start", "key", []), ("key", "start", []), ("start", "exit", ["gold"])]
        self.assertEqual(reachable_exit(rooms, edges, "start", "exit")["status"], "REACHABLE")
        self.assertEqual(reachable_exit(rooms, edges[::2], "start", "exit")["status"], "UNREACHABLE")

    def test_key_behind_own_lock(self):
        result = reachable_exit({"start": [], "exit": ["gold"]}, [("start", "exit", ["gold"])], "start", "exit")
        self.assertEqual(result["status"], "UNREACHABLE")
        self.assertFalse(result["promotion_authorized"])

    def test_unknown_endpoint(self):
        with self.assertRaises(ValueError):
            reachable_exit({"start": [], "exit": []}, [("start", "missing", [])], "start", "exit")
