import unittest
import io
from fps_runtime_comparison import compare_benchmarks
from fps_device_context import parse_fps_device_context, bind_fps_evidence

SAMPLE = """FPS_BENCHMARK_DEVICE: vendor=NVIDIA Corporation | renderer=GeForce RTX 3060 Ti/PCIe/SSE2 | gl_version=4.6.0
FPS_BENCHMARK_CONTEXT: mode=cathedral-sweep seed=18484 level_seed=42 room=71 position=(12.5,8.25) yaw_rad=1.570796 pitch_rad=0.0 fov_rad=1.047197 drawable=1920x1080 size_known=1 swap_interval=0 swap_known=1
"""

class FPSDeviceContextTests(unittest.TestCase):
    def test_extracts_only_explicit_device_and_display_values(self):
        result = parse_fps_device_context(SAMPLE)
        ctx = result["context"]
        self.assertIn("GeForce RTX 3060 Ti", ctx["hardware"])
        self.assertEqual(ctx["resolution"], "1920x1080")
        self.assertEqual(ctx["vsync"], "swap_interval=0")
        self.assertIn("run_seed=18484;level_seed=42", ctx["seed"])
        self.assertIn("room=71", ctx["scene"])
        self.assertFalse(result["producer_authenticated"])
        self.assertEqual(result["status"], "NOT_VERIFIED")
        self.assertFalse(result["promotion_authorized"])

    def test_gdi_generic_is_flagged_as_software_renderer_candidate(self):
        software_sample = SAMPLE.replace(
            "renderer=GeForce RTX 3060 Ti/PCIe/SSE2",
            "renderer=GDI Generic",
        ).replace("vendor=NVIDIA Corporation", "vendor=Microsoft Corporation")
        result = parse_fps_device_context(software_sample)
        self.assertEqual(result["renderer_classification"], "software_candidate")
        self.assertFalse(result["hardware_acceleration_verified"])
        self.assertEqual(result["status"], "NOT_VERIFIED")
        self.assertFalse(result["promotion_authorized"])

    def test_unrecognized_renderer_is_not_claimed_as_hardware_verified(self):
        result = parse_fps_device_context(SAMPLE)
        self.assertEqual(result["renderer_classification"], "unclassified")
        self.assertFalse(result["hardware_acceleration_verified"])

    def test_missing_unknown_and_duplicate_records_fail_closed(self):
        variants = [
            SAMPLE.replace("vendor=NVIDIA Corporation", "vendor=unknown"),
            SAMPLE.replace("size_known=1", "size_known=0"),
            SAMPLE.replace("swap_known=1", "swap_known=0"),
            SAMPLE.replace("drawable=1920x1080", "drawable=0x1080"),
            SAMPLE + "FPS_BENCHMARK_DEVICE: vendor=NVIDIA | renderer=GPU | gl_version=4.6\n",
            SAMPLE.replace("room=71", "room=999999999999999999999"),
        ]
        for value in variants:
            with self.subTest(value=value), self.assertRaises(ValueError):
                parse_fps_device_context(value)

    def test_non_finite_or_invalid_camera_values_fail(self):
        for value in (SAMPLE.replace("yaw_rad=1.570796", "yaw_rad=nan"),
                      SAMPLE.replace("fov_rad=1.047197", "fov_rad=0"),
                      SAMPLE.replace("position=(12.5,8.25)", "position=(nan,8.25)")):
            with self.subTest(value=value), self.assertRaises(ValueError):
                parse_fps_device_context(value)

    def test_binding_does_not_authenticate_caller_supplied_hashes(self):
        parsed = parse_fps_device_context(SAMPLE)
        bound = bind_fps_evidence(parsed, revision="a" * 40, run_id=123,
                                  csv_sha256="b" * 64, evidence_sha256="c" * 64)
        self.assertEqual(bound["provenance"]["run_id"], 123)
        self.assertFalse(bound["provenance"]["producer_authenticated"])
        self.assertEqual(bound["status"], "NOT_VERIFIED")
        self.assertFalse(bound["promotion_authorized"])

    def test_parsed_context_is_accepted_by_runtime_comparator(self):
        context = parse_fps_device_context(SAMPLE)["context"]
        header = "elapsed_s,frames,average_frame_ms,max_frame_ms,frames_over_33ms,frames_over_50ms\n"
        baseline = io.StringIO(header + "30,1800,16.6,42,12,2\n")
        candidate = io.StringIO(header + "30,1890,15.8,39,9,1\n")
        result = compare_benchmarks(baseline, candidate, context, dict(context))
        self.assertAlmostEqual(result["fps_change_percent"], 5.0)
        self.assertFalse(result["observed_fps_drop"])
        self.assertEqual(result["status"], "NOT_VERIFIED")
        self.assertFalse(result["promotion_authorized"])

    def test_device_mismatch_blocks_runtime_comparison(self):
        context = parse_fps_device_context(SAMPLE)["context"]
        changed = dict(context)
        changed["hardware"] = "different GPU"
        header = "elapsed_s,frames,average_frame_ms,max_frame_ms,frames_over_33ms,frames_over_50ms\n"
        baseline = io.StringIO(header + "30,1800,16.6,42,12,2\n")
        candidate = io.StringIO(header + "30,1800,16.6,42,12,2\n")
        with self.assertRaises(ValueError):
            compare_benchmarks(baseline, candidate, context, changed)

    def test_duplicate_or_malformed_camera_position_fails_closed(self):
        variants = [
            SAMPLE.rstrip() + " position=\n",
            SAMPLE.rstrip() + " seed=\n",
            SAMPLE.replace("position=(12.5,8.25)",
                           "position=(12.5,8.25) position=(3.0,4.0)"),
            SAMPLE.replace("position=(12.5,8.25)", "position=(12.5,8.25)trailing"),
        ]
        for value in variants:
            with self.subTest(value=value), self.assertRaises(ValueError):
                parse_fps_device_context(value)

    def test_duplicate_context_fields_fail_closed(self):
        variants = [
            SAMPLE.replace("seed=18484", "seed=18484 seed=18484"),
            SAMPLE.replace("swap_interval=0", "swap_interval=0 swap_interval=1"),
            SAMPLE.replace("drawable=1920x1080", "drawable=1920x1080 drawable=1280x720"),
        ]
        for value in variants:
            with self.subTest(value=value), self.assertRaises(ValueError):
                parse_fps_device_context(value)

    def test_binding_rejects_boolean_and_nonpositive_run_ids(self):
        parsed = parse_fps_device_context(SAMPLE)
        for run_id in (True, False, 0, -1):
            with self.subTest(run_id=run_id), self.assertRaises(ValueError):
                bind_fps_evidence(parsed, revision="a" * 40, run_id=run_id,
                                  csv_sha256="b" * 64, evidence_sha256="c" * 64)

    def test_binding_rejects_malformed_digests(self):
        parsed = parse_fps_device_context(SAMPLE)
        for digest in ("", "not-a-digest", "g" * 64, "a" * 63):
            with self.subTest(digest=digest), self.assertRaises(ValueError):
                bind_fps_evidence(parsed, revision="a" * 40, run_id=123,
                                  csv_sha256=digest, evidence_sha256="c" * 64)

    def test_invalid_provenance_fails(self):
        parsed = parse_fps_device_context(SAMPLE)
        with self.assertRaises(ValueError):
            bind_fps_evidence(parsed, revision="main", run_id=1,
                              csv_sha256="b" * 64, evidence_sha256="c" * 64)

if __name__ == "__main__":
    unittest.main()
