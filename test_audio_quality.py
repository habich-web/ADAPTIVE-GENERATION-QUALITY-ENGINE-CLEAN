import unittest
from audio_quality import measure_pcm, cue_coverage

class AudioQualityTests(unittest.TestCase):
    def test_silence(self):
        result = measure_pcm([0,0], 8000)
        self.assertTrue(result["silent"])
        self.assertEqual(result["rms"], 0)
        self.assertFalse(result["promotion_authorized"])

    def test_full_scale(self):
        result = measure_pcm([-1,1], 8000)
        self.assertEqual(result["full_scale_samples"], 2)
        self.assertEqual(result["loop_boundary_delta"], 2)
        self.assertEqual(result["rms"], 1)

    def test_invalid(self):
        for samples in ([], [float("nan")], [float("inf")], [True], [1.1]):
            with self.subTest(samples=samples), self.assertRaises(ValueError):
                measure_pcm(samples, 8000)
        with self.assertRaises(ValueError):
            measure_pcm([0], 0)

    def test_cue_coverage(self):
        result = cue_coverage(["jump", "damage"], ["jump"], ["damage"])
        self.assertEqual(result["missing_audio"], ["damage"])
        self.assertEqual(result["missing_visual"], ["jump"])
        self.assertFalse(result["promotion_authorized"])

    def test_invalid_cues(self):
        for invalid in (["jump", "jump"], [""], [1], "jump"):
            with self.assertRaises(ValueError):
                cue_coverage(invalid, [], [])
