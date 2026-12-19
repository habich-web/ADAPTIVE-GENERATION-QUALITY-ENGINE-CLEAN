import io
import unittest
from fps_runtime_comparison import compare_benchmarks

CTX=dict(hardware='test',scene='cathedral',resolution='1920x1080',vsync=False,settings='default',seed=42)
def sample(frames=1800,seconds=30):
    return io.StringIO('elapsed_s,frames,average_frame_ms,max_frame_ms,frames_over_33ms,frames_over_50ms\n'+f'{seconds},{frames},16,60,10,2\n')
class RuntimeComparisonTests(unittest.TestCase):
    def test_drop(self):
        r=compare_benchmarks(sample(),sample(1620),CTX,CTX)
        self.assertAlmostEqual(r['fps_change_percent'],-10)
        self.assertTrue(r['observed_fps_drop'])
        self.assertFalse(r['promotion_authorized'])
    def test_improvement(self):
        self.assertFalse(compare_benchmarks(sample(),sample(1900),CTX,CTX)['observed_fps_drop'])
    def test_conditions_and_duration(self):
        with self.assertRaises(ValueError): compare_benchmarks(sample(),sample(),CTX,dict(CTX,vsync=True))
        with self.assertRaises(ValueError): compare_benchmarks(sample(),sample(seconds=29),CTX,CTX)
