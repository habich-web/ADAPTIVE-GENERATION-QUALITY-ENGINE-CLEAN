import io
import unittest
from fps_runtime_csv import summarize_fps_csv

HEADER='elapsed_s,frames,average_frame_ms,max_frame_ms,frames_over_33ms,frames_over_50ms\n'
class FPSRuntimeTests(unittest.TestCase):
    def test_weighted_windows(self):
        r=summarize_fps_csv(io.StringIO(HEADER+'5,300,16,40,2,0\n2,60,30,70,10,3\n'))
        self.assertAlmostEqual(r['average_fps'],360/7)
        self.assertAlmostEqual(r['average_frame_ms'],(300*16+60*30)/360)
        self.assertEqual(r['max_frame_ms'],70)
        self.assertEqual(r['frames_over_50ms'],3)
        self.assertIsNone(r['one_percent_low_fps'])
        self.assertFalse(r['promotion_authorized'])
    def test_invalid(self):
        for data in ('','5,10,nan,40,0,0\n','5,10,20,40,2,3\n','0,10,20,40,0,0\n'):
            with self.subTest(data=data),self.assertRaises(ValueError):
                summarize_fps_csv(io.StringIO(HEADER+data))
