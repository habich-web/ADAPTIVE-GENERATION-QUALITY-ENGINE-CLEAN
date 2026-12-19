import unittest
from visual import analyze_rgb
class VisualTests(unittest.TestCase):
    def test_black(self):
        self.assertIn('mostly_dark',analyze_rgb(2,2,[(0,0,0)]*4)['warnings'])
    def test_white(self):
        self.assertIn('mostly_bright',analyze_rgb(2,2,[(255,255,255)]*4)['warnings'])
    def test_uniform(self):
        self.assertIn('low_contrast',analyze_rgb(2,2,[(128,128,128)]*4)['warnings'])
    def test_edges(self):
        self.assertAlmostEqual(analyze_rgb(2,2,[(0,0,0),(255,255,255)]*2)['edge_strength'],.5)
    def test_palette(self):
        self.assertGreater(analyze_rgb(2,2,[(255,0,0),(0,255,0),(0,0,255),(255,255,0)])['palette_entropy'],0)
    def test_bad_pixel(self):
        with self.assertRaises(ValueError): analyze_rgb(1,1,[(256,0,0)])
    def test_bad_size(self):
        with self.assertRaises(ValueError): analyze_rgb(2,2,[(0,0,0)])
