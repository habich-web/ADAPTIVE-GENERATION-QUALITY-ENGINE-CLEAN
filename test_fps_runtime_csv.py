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

    def test_ambiguous_columns_and_ragged_windows(self):
        for data in (
            HEADER.strip()+',frames\n5,10,20,40,2,1,20\n',
            HEADER.strip()+',\n5,10,20,40,2,1,20\n',
            HEADER+'5,10,20,40,2,1,20\n',
            HEADER.strip()+',extra\n5,10,20,40,2,1\n',
        ):
            with self.subTest(data=data), self.assertRaises(ValueError):
                summarize_fps_csv(io.StringIO(data))

    def test_nonfinite_derived_values(self):
        for row in ('1e-320,10,20,40,2,1\n','5,'+'9'*400+',20,40,2,1\n'):
            with self.subTest(row=row), self.assertRaises(ValueError):
                summarize_fps_csv(io.StringIO(HEADER+row))

    def test_extra_named_renderer_columns_remain_supported(self):
        data=HEADER.strip()+',average_gl_submissions\n5,300,16,40,2,0,5100\n'
        result=summarize_fps_csv(io.StringIO(data))
        self.assertEqual(result['average_fps'],60)
        self.assertEqual(result['status'],'NOT_VERIFIED')
        self.assertFalse(result['promotion_authorized'])

    def test_extreme_but_finite_rate_remains_supported(self):
        result=summarize_fps_csv(io.StringIO(HEADER+'1e308,1,20,40,0,0\n'))
        self.assertGreater(result['average_fps'],0)
        self.assertEqual(result['average_fps'],1e-308)
        self.assertFalse(result['promotion_authorized'])

    def test_smallest_positive_frame_duration(self):
        result=summarize_fps_csv(io.StringIO(HEADER+'1,1,5e-324,5e-324,0,0\n'))
        self.assertEqual(result['average_frame_ms'],5e-324)
        self.assertFalse(result['promotion_authorized'])

    def test_accumulated_window_overflow(self):
        for row in ('1e308,1,20,40,0,0\n', '1,1,1e308,1e308,0,0\n'):
            with self.subTest(row=row), self.assertRaisesRegex(ValueError, 'empty or invalid benchmark'):
                summarize_fps_csv(io.StringIO(HEADER+row*2))
