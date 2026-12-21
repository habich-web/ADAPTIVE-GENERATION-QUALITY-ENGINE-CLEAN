import unittest
from audio_quality import measure_pcm, cue_coverage, measure_loop_transition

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

    def test_continuous_loop_transition(self):
        result = measure_loop_transition([-.5, -.25], [0, .25], 8000)
        self.assertEqual(result["seam_amplitude_delta"], .25)
        self.assertEqual(result["seam_step_deviation"], 0)
        self.assertEqual(result["listening_quality"], "NOT_VERIFIED")
        self.assertFalse(result["promotion_authorized"])

    def test_discontinuous_loop_transition(self):
        result = measure_loop_transition([-.5, -.5], [.5, .5], 8000)
        self.assertEqual(result["seam_amplitude_delta"], 1)
        self.assertEqual(result["seam_step_deviation"], 1)

    def test_zero_amplitude_seam_can_still_change_slope(self):
        result = measure_loop_transition([-.5, 0], [0, -.5], 8000)
        self.assertEqual(result["seam_amplitude_delta"], 0)
        self.assertEqual(result["seam_step_deviation"], .5)

    def test_invalid_loop_transition(self):
        for tail, head, rate in (([0], [0, 0], 8000), ([0, 0], [0, float("nan")], 8000),
                                 ([0, 0], [0, 0], 0), ([True, 0], [0, 0], 8000)):
            with self.subTest(tail=tail, head=head, rate=rate), self.assertRaises(ValueError):
                measure_loop_transition(tail, head, rate)
