import unittest
from fps_runtime_comparison import classify_benchmark_flags

class BenchmarkFlagAttributionTests(unittest.TestCase):
    def test_isolated_vbo(self):
        cache = "RETRO_FPS_CACHED_WALL_ARRAYS"
        vbo = "RETRO_FPS_WALL_VBO"
        result = classify_benchmark_flags([cache], [cache, vbo])
        self.assertEqual(result["classification"], "isolated")
        self.assertEqual(result["added"], [vbo])
        self.assertFalse(result["promotion_authorized"])
        self.assertEqual(classify_benchmark_flags([], [cache,vbo])["classification"], "combined")
        self.assertEqual(classify_benchmark_flags([cache], [cache])["classification"], "unchanged")
        self.assertEqual(classify_benchmark_flags([cache], [])["removed"], [cache])

    def test_invalid_flags(self):
        for flags in (None, "RETRO_FPS_A", ["RETRO_FPS_A"]*2, ["invalid"], [1], ["RETRO_FPS_"]):
            with self.assertRaises(ValueError):
                classify_benchmark_flags(flags, [])
