import unittest
import copy
import json
from audio_quality import measure_pcm, cue_coverage, measure_loop_transition, validate_instrument_manifest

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

    def instrument_manifest(self):
        recipe = {"id": "lead", "provenance": "original-procedural",
                  "oscillator": "triangle", "frequency_hz": 440, "gain": .5,
                  "envelope": {"attack_s": .01, "decay_s": .2,
                               "sustain": .5, "release_s": .1}}
        return {"schema_version": 1, "seed": 42,
                "instruments": [recipe, dict(recipe, id="bass", frequency_hz=110)]}

    def test_instrument_manifest_canonical_order(self):
        manifest = self.instrument_manifest()
        result = validate_instrument_manifest(manifest)
        manifest["instruments"].reverse()
        manifest["instruments"][0] = dict(reversed(list(manifest["instruments"][0].items())))
        manifest["instruments"][0]["frequency_hz"] = 110.0
        self.assertEqual(json.dumps(result), json.dumps(validate_instrument_manifest(manifest)))
        self.assertEqual([x["id"] for x in result["instruments"]], ["bass", "lead"])
        self.assertFalse(result["promotion_authorized"])
        self.assertEqual(result["listening_quality"], "NOT_VERIFIED")

    def test_invalid_instrument_recipes(self):
        for key, value in (("id", "bass"), ("id", "bad/id"), ("id", "é"),
                           ("gain", True), ("gain", float("nan")), ("gain", 1.01),
                           ("frequency_hz", 10**400), ("frequency_hz", float("inf")),
                           ("frequency_hz", 19), ("oscillator", "external"),
                           ("provenance", "unknown"), ("envelope", {"sustain": .5})):
            with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                manifest = self.instrument_manifest()
                manifest["instruments"][0][key] = value
                validate_instrument_manifest(manifest)
        for key, value in (("sustain", -.01), ("release_s", 11), ("attack_s", float("nan"))):
            with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                manifest = self.instrument_manifest()
                manifest["instruments"][0]["envelope"][key] = value
                validate_instrument_manifest(manifest)

    def test_instrument_manifest_rejects_unknown_fields_and_invalid_seed(self):
        for key, value in (("seed", True), ("seed", -1), ("seed", 2**32),
                           ("schema_version", True), ("schema_version", 2),
                           ("instruments", []), ("unexpected", True)):
            with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                manifest = self.instrument_manifest()
                manifest[key] = value
                validate_instrument_manifest(manifest)
        manifest = self.instrument_manifest()
        manifest["instruments"][0]["extra"] = "not accepted"
        with self.assertRaises(ValueError):
            validate_instrument_manifest(manifest)

    def test_instrument_manifest_does_not_mutate_input(self):
        manifest = self.instrument_manifest()
        before = copy.deepcopy(manifest)
        result = validate_instrument_manifest(manifest)
        result["instruments"][0]["envelope"]["sustain"] = .9
        self.assertEqual(manifest, before)

    def test_melodic_diversity_transposition(self):
        from audio_quality import measure_melodic_diversity
        result = measure_melodic_diversity([[60, 62, 64], [72, 74, 76], [60, 64, 62]])
        self.assertEqual(result["unique_interval_patterns"], 2)
        self.assertEqual(result["duplicate_count"], 1)
        self.assertAlmostEqual(result["unique_fraction"], 2/3)
        self.assertEqual(result["listening_quality"], "NOT_VERIFIED")
        self.assertFalse(result["promotion_authorized"])

    def test_melodic_diversity_invalid(self):
        from audio_quality import measure_melodic_diversity
        for invalid in ([], [[60]], [[True, 60]], [[-1, 60]], [[60, 128]], [[60, 60.0]], "abc"):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                measure_melodic_diversity(invalid)

    def test_melodic_diversity_repeated_notes(self):
        from audio_quality import measure_melodic_diversity
        melodies = [[60, 60], [70, 70], [60, 60, 60]]
        before = copy.deepcopy(melodies)
        self.assertEqual(measure_melodic_diversity(melodies)["unique_interval_patterns"], 2)
        self.assertEqual(melodies, before)

    def test_melodic_diversity_bounds(self):
        from audio_quality import measure_melodic_diversity
        melody = [60] * 1024
        self.assertEqual(measure_melodic_diversity([melody] * 128)["duplicate_count"], 127)
        for invalid in ([melody] * 129, [[60] * 1025]):
            with self.subTest(length=len(invalid)), self.assertRaises(ValueError):
                measure_melodic_diversity(invalid)

    def test_melodic_diversity_order_independent(self):
        from audio_quality import measure_melodic_diversity
        melodies = [[60, 62, 64], [72, 74, 76], [60, 64, 62]]
        self.assertEqual(measure_melodic_diversity(melodies),
                         measure_melodic_diversity(list(reversed(melodies))))

    def test_rhythmic_diversity_tempo_invariance(self):
        from audio_quality import measure_rhythmic_diversity
        patterns = [[1, 2, 1], [4, 8, 4], [2, 1, 1]]
        before = copy.deepcopy(patterns)
        result = measure_rhythmic_diversity(patterns)
        self.assertEqual(result["unique_rhythm_patterns"], 2)
        self.assertEqual(result["duplicate_count"], 1)
        self.assertFalse(result["promotion_authorized"])
        self.assertEqual(result["listening_quality"], "NOT_VERIFIED")
        self.assertEqual(patterns, before)
        self.assertEqual(result, measure_rhythmic_diversity(patterns[::-1]))

    def test_rhythmic_diversity_invalid(self):
        from audio_quality import measure_rhythmic_diversity
        for invalid in ([], [[1]], [[0, 1]], [[True, 1]], [[1, 65537]],
                        [[1, 1.0]], [[1] * 1025], [[1, 2]] * 129):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                measure_rhythmic_diversity(invalid)

    def test_melodic_fragment_diversity_transposed_overlap(self):
        from audio_quality import measure_melodic_fragment_diversity
        melodies = [[60, 62, 64, 66, 68], [70, 72, 74, 76]]
        before = copy.deepcopy(melodies)
        result = measure_melodic_fragment_diversity(melodies)
        self.assertEqual(result["fragment_count"], 3)
        self.assertEqual(result["unique_fragment_count"], 1)
        self.assertEqual(result["duplicate_count"], 2)
        self.assertEqual(result, measure_melodic_fragment_diversity(melodies[::-1]))
        self.assertEqual(melodies, before)
        self.assertFalse(result["promotion_authorized"])

    def test_melodic_fragment_diversity_empty_and_invalid(self):
        from audio_quality import measure_melodic_fragment_diversity
        self.assertIsNone(measure_melodic_fragment_diversity([[60, 62]])["unique_fraction"])
        for size in (True, 2, 17, 4.0):
            with self.assertRaises(ValueError):
                measure_melodic_fragment_diversity([[60, 62]], size)
        with self.assertRaises(ValueError):
            measure_melodic_fragment_diversity([[60, 128]])

    def test_instrument_diversity_ignores_identifier(self):
        from audio_quality import measure_instrument_diversity
        recipe = {"id": "a", "provenance": "original-procedural",
                  "oscillator": "sine", "frequency_hz": 440, "gain": 0.5,
                  "envelope": {"attack_s": 0.1, "decay_s": 0.2,
                               "sustain": 0.5, "release_s": 0.3}}
        manifest = {"schema_version": 1, "seed": 1,
                    "instruments": [recipe, dict(recipe, id="b"),
                                    dict(recipe, id="c", oscillator="triangle")]}
        before = copy.deepcopy(manifest)
        result = measure_instrument_diversity(manifest)
        self.assertEqual(result["unique_recipe_count"], 2)
        self.assertEqual(result["duplicate_count"], 1)
        self.assertEqual(result["oscillator_count"], 2)
        self.assertFalse(result["promotion_authorized"])
        self.assertEqual(manifest, before)
        manifest["instruments"].reverse()
        self.assertEqual(result, measure_instrument_diversity(manifest))
        manifest["instruments"][0]["gain"] = 2
        with self.assertRaises(ValueError):
            measure_instrument_diversity(manifest)

    def test_shared_music_fixture(self):
        from audio_quality import measure_music_fixture
        fixture = {"melodies": [[60, 62, 64, 65]], "rhythms": [[1, 2]],
                   "instrument_manifest": {"schema_version": 1, "seed": 1,
                       "instruments": [{"id": "a", "provenance": "original-procedural",
                           "oscillator": "sine", "frequency_hz": 440, "gain": 0.5,
                           "envelope": {"attack_s": 0.1, "decay_s": 0.2,
                                        "sustain": 0.5, "release_s": 0.3}}]}}
        before = copy.deepcopy(fixture)
        result = measure_music_fixture(fixture)
        self.assertEqual(set(result), {"melodic", "rhythmic", "fragments",
                                       "instruments", "listening_quality", "promotion_authorized"})
        self.assertEqual(result["listening_quality"], "NOT_VERIFIED")
        self.assertFalse(result["promotion_authorized"])
        self.assertEqual(fixture, before)
        with self.assertRaises(ValueError):
            measure_music_fixture(dict(fixture, rhythms=[[0, 1]]))
        with self.assertRaises(ValueError):
            measure_music_fixture(dict(fixture, extra=True))

    def test_music_evidence_binding(self):
        from audio_quality import measure_music_evidence
        from unittest.mock import patch
        evidence = {"factory": "fps", "revision": "a" * 40, "seed": 1,
                    "fixture": {"instrument_manifest": {"seed": 1}}}
        with patch("audio_quality.measure_music_fixture", return_value={"promotion_authorized": False}):
            result = measure_music_evidence(evidence)
            self.assertEqual(result["revision"], "a" * 40)
            self.assertEqual(result["runtime_quality"], "NOT_VERIFIED")
            self.assertFalse(result["promotion_authorized"])
            for changes in ({"factory": "unknown"}, {"revision": "main"},
                            {"seed": True}, {"seed": 2}):
                with self.assertRaises(ValueError):
                    measure_music_evidence(dict(evidence, **changes))

    def test_rhythm_internal_variation(self):
        from audio_quality import measure_rhythmic_diversity
        result = measure_rhythmic_diversity([[1, 1], [2, 2], [1, 3], [2, 6]])
        self.assertEqual(result["uniform_pattern_count"], 2)
        self.assertEqual(result["varied_pattern_count"], 2)
        self.assertEqual(result["unique_rhythm_patterns"], 2)
        self.assertFalse(result["promotion_authorized"])

    def test_music_pair_alignment(self):
        from audio_quality import measure_music_pair_alignment
        for melodies, rhythms, expected in (([[60, 62]], [[1, 2]], True),
                ([[60, 62, 64]], [[1, 2]], False),
                ([[60, 62], [64, 65]], [[1, 2]], False)):
            result = measure_music_pair_alignment(melodies, rhythms)
            self.assertEqual(result["all_aligned"], expected)
            self.assertFalse(result["promotion_authorized"])
        with self.assertRaises(ValueError):
            measure_music_pair_alignment([[60, 62]], [[0, 1]])
