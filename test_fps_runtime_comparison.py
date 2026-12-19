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


class DeviceCaptureComparisonTests(unittest.TestCase):
    log = """FPS_BENCHMARK_DEVICE: vendor=Test | renderer=llvmpipe | gl_version=4.6
FPS_BENCHMARK_CONTEXT: mode=cathedral-sweep seed=18484 level_seed=42 room=71 position=(12.5,8.25) yaw_rad=1.57 pitch_rad=0 fov_rad=1.047 drawable=1920x1080 size_known=1 swap_interval=0 swap_known=1
"""

    def test_device_capture_rates_and_trust(self):
        from fps_runtime_comparison import compare_device_captures
        result = compare_device_captures(sample(100), sample(200), self.log, self.log)
        self.assertAlmostEqual(result['fps_change_percent'], 100)
        self.assertAlmostEqual(result['slow_frame_change_percentage_points']['frames_over_50ms'], -1)
        self.assertEqual(result['renderer_classification'], 'software_candidate')
        self.assertEqual(result['status'], 'NOT_VERIFIED')
        for key in ('producer_authenticated','hardware_acceleration_verified','promotion_authorized'):
            self.assertFalse(result[key])

    def test_mismatch_rejected_before_csv_consumption(self):
        from fps_runtime_comparison import compare_device_captures
        for token, other, field in [
            ('llvmpipe', 'GPU', 'hardware'), ('1920x1080','1280x720','resolution'),
            ('room=71','room=70','scene'), ('level_seed=42','level_seed=43','seed'),
            ('swap_interval=0','swap_interval=1','vsync'), ('fov_rad=1.047','fov_rad=1','settings')
        ]:
            stream = sample()
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, field):
                compare_device_captures(stream, sample(), self.log, self.log.replace(token, other))
            self.assertEqual(stream.tell(), 0)

    def test_missing_log_and_short_capture(self):
        from fps_runtime_comparison import compare_device_captures
        with self.assertRaises(ValueError):
            compare_device_captures(sample(), sample(), self.log, '')
        with self.assertRaises(ValueError):
            compare_device_captures(sample(), sample(seconds=29), self.log, self.log)
