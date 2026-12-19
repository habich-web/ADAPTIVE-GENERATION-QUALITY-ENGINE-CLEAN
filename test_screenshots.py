import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from PIL import Image
from screenshots import load_screenshot, inspect_screenshot, compare_screenshots, attach_screenshot

class ScreenshotTests(unittest.TestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory(); self.addCleanup(self.tmp.cleanup); self.root=Path(self.tmp.name)
    def make(self,name,color,size=(16,16),mode='RGB'):
        p=self.root/name; Image.new(mode,size,color).save(p); return p
    def test_png(self):
        r=inspect_screenshot(self.make('a.png',(0,0,0))); self.assertIn('mostly_dark',r['metrics']['warnings']); self.assertEqual(len(r['sha256']),64)
    def test_jpeg(self):
        self.assertEqual(load_screenshot(self.make('a.jpg',(255,255,255)))[0]['width'],16)
    def test_bmp(self):
        self.assertEqual(len(load_screenshot(self.make('a.bmp',(0,0,0)))[0]['pixels']),256)
    def test_compare(self):
        a=self.make('a.png',(128,128,128)); b=self.make('b.png',(0,0,0)); r=compare_screenshots(a,b); self.assertLess(r['delta']['mean_luminance'],0); self.assertIn('mostly_dark',r['new_warnings'])
    def test_resolution(self):
        with self.assertRaises(ValueError): compare_screenshots(self.make('a.png',(0,0,0)),self.make('b.png',(0,0,0),(8,8)))
    def test_alpha(self):
        with self.assertRaises(ValueError): load_screenshot(self.make('a.png',(0,0,0,0),mode='RGBA'))
    def test_attach(self):
        m={'level':{}}; r=attach_screenshot(m,self.make('a.png',(0,0,0))); self.assertNotIn('image',m); self.assertEqual(r['image']['height'],16)
    def test_resize(self):
        r,_=load_screenshot(self.make('a.png',(0,0,0),(2048,32))); self.assertEqual((r['width'],r['height']),(1024,16))
    def test_invalid(self):
        p=self.root/'bad.png'; p.write_bytes(b'bad'); self.assertRaises(OSError,load_screenshot,p)
