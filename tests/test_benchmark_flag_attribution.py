import unittest
from fps_runtime_comparison import classify_benchmark_flags

class BenchmarkFlagAttributionTests(unittest.TestCase):
    def test_isolated_vbo(self):
        cache = "RETRO_FPS_CACHED_WALL_ARRAYS"
        vbo = "RETRO_FPS_WALL_VBO"
        result = classify_benchmark_flags([cache], [cache, vbo])
        self.assertEqual(result["classification"], "isolated")
        self.assertEqual(result["added"], [vbo])
        self.assertFalse(result["promotion_authorized"])
        self.assertEqual(classify_benchmark_flags([], [cache,vbo])["classification"], "combined")
        self.assertEqual(classify_benchmark_flags([cache], [cache])["classification"], "unchanged")
        self.assertEqual(classify_benchmark_flags([cache], [])["removed"], [cache])

    def test_invalid_flags(self):
        for flags in (None, "RETRO_FPS_A", ["RETRO_FPS_A"]*2, ["invalid"], [1], ["RETRO_FPS_"]):
            with self.assertRaises(ValueError):
                classify_benchmark_flags(flags, [])


    def test_fixed_sweep_report(self):
        from fps_runtime_comparison import classify_fixed_sweep_report
        report = dict(mode="fixed camera, rendering only",
                      order=["off","on","on","off"],
                      baseline_flags=["RETRO_FPS_CACHED_WALL_ARRAYS"],
                      flags=["RETRO_FPS_CACHED_WALL_ARRAYS","RETRO_FPS_WALL_VBO"])
        self.assertEqual(classify_fixed_sweep_report(report)["classification"], "isolated")
        for key in ("baseline_flags", "flags", "order", "mode"):
            invalid = dict(report)
            del invalid[key]
            with self.assertRaises(ValueError):
                classify_fixed_sweep_report(invalid)


    def test_sweep_outcome(self):
        from fps_runtime_comparison import assess_fixed_sweep_outcome
        report = dict(mode="fixed camera, rendering only", order=["off","on","on","off"],
                      baseline_flags=["RETRO_FPS_CACHED_WALL_ARRAYS"],
                      flags=["RETRO_FPS_CACHED_WALL_ARRAYS","RETRO_FPS_WALL_VBO"],
                      baseline_ms_per_frame=45.30759305555556,
                      lod_ms_per_frame=56.97060444444445)
        result = assess_fixed_sweep_outcome(report)
        self.assertTrue(result["observed_fps_drop"])
        self.assertAlmostEqual(result["fps_change_percent"], -20.47, places=2)
        self.assertFalse(result["promotion_authorized"])
        for value in (0, -1, True, float("nan"), float("inf"), None):
            with self.assertRaises(ValueError):
                assess_fixed_sweep_outcome(dict(report, lod_ms_per_frame=value))


    def test_sweep_experiment_identity(self):
        from fps_runtime_comparison import fixed_sweep_experiment_key
        report = dict(mode="fixed camera, rendering only", order=["off","on","on","off"],
                      executable_sha256="a"*64, device="GPU", context="camera",
                      frames_per_run=360, baseline_flags=["RETRO_FPS_A"],
                      flags=["RETRO_FPS_A","RETRO_FPS_B"])
        key = fixed_sweep_experiment_key(report)
        self.assertEqual(key, fixed_sweep_experiment_key(dict(report, flags=list(reversed(report["flags"])))))
        self.assertNotEqual(key, fixed_sweep_experiment_key(dict(report, executable_sha256="b"*64)))
        self.assertNotEqual(key, fixed_sweep_experiment_key(dict(report, context="other camera")))
        for field in ("device","context","frames_per_run","executable_sha256"):
            invalid = dict(report)
            del invalid[field]
            with self.assertRaises(ValueError):
                fixed_sweep_experiment_key(invalid)


    def test_sweep_summary_consistency(self):
        from fps_runtime_comparison import validate_fixed_sweep_summary
        report = dict(mode="fixed camera, rendering only", order=["off","on","on","off"],
                      baseline_flags=[], flags=["RETRO_FPS_A"],
                      rotation_metrics=[dict(setting=s,mean_ms=m) for s,m in
                                        zip(["off","on","on","off"],[9,12,12,11])],
                      baseline_ms_per_frame=10, lod_ms_per_frame=12,
                      frame_time_change_percent=20)
        self.assertTrue(validate_fixed_sweep_summary(report)["summary_consistent"])
        for field in ("baseline_ms_per_frame","lod_ms_per_frame","frame_time_change_percent"):
            with self.assertRaises(ValueError):
                validate_fixed_sweep_summary(dict(report, **{field: 99}))


    def test_sweep_ledger_record(self):
        from fps_runtime_comparison import fixed_sweep_ledger_record
        report = dict(mode="fixed camera, rendering only", order=["off","on","on","off"],
                      executable_sha256="a"*64, device="GPU", context="camera",
                      frames_per_run=360, baseline_flags=[], flags=["RETRO_FPS_A"],
                      rotation_metrics=[dict(setting=s,mean_ms=m) for s,m in
                                        zip(["off","on","on","off"],[10,12,12,10])],
                      baseline_ms_per_frame=10, lod_ms_per_frame=12,
                      frame_time_change_percent=20)
        record = fixed_sweep_ledger_record(report)
        self.assertEqual(len(record["experiment_id"]),64)
        self.assertTrue(record["observed_fps_drop"])
        self.assertFalse(record["promotion_authorized"])
        self.assertEqual(record,fixed_sweep_ledger_record(report))
        with self.assertRaises(ValueError):
            fixed_sweep_ledger_record(dict(report, frame_time_change_percent=99))


    def test_sweep_history_groups_repeated_measurements(self):
        from fps_runtime_comparison import summarize_fixed_sweep_history
        report = dict(mode="fixed camera, rendering only", order=["off","on","on","off"],
                      executable_sha256="a"*64, device="GPU", context="camera",
                      frames_per_run=360, baseline_flags=[], flags=["RETRO_FPS_A"],
                      rotation_metrics=[dict(setting=s,mean_ms=m) for s,m in
                                        zip(["off","on","on","off"],[10,12,12,10])],
                      baseline_ms_per_frame=10, lod_ms_per_frame=12,
                      frame_time_change_percent=20)
        groups = summarize_fixed_sweep_history([report, report, dict(report, executable_sha256="b"*64)])
        self.assertEqual(sorted(g["measurements"] for g in groups),[1,2])
        self.assertEqual(sum(g["observed_drops"] for g in groups),3)
        self.assertTrue(all(not g["promotion_authorized"] for g in groups))


    def test_save_fixed_sweep_history(self):
        import json
        import tempfile
        from pathlib import Path
        from fps_runtime_comparison import save_fixed_sweep_history
        report = dict(mode="fixed camera, rendering only", order=["off","on","on","off"],
                      executable_sha256="a"*64, device="GPU", context="camera",
                      frames_per_run=360, baseline_flags=[], flags=["RETRO_FPS_A"],
                      rotation_metrics=[dict(setting=s,mean_ms=m) for s,m in
                                        zip(["off","on","on","off"],[10,12,12,10])],
                      baseline_ms_per_frame=10, lod_ms_per_frame=12,
                      frame_time_change_percent=20)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/"history.json"
            self.assertEqual(save_fixed_sweep_history(path,[report,report]),2)
            before = path.read_bytes()
            self.assertEqual(len(json.loads(before)["records"]),2)
            with self.assertRaises(ValueError):
                save_fixed_sweep_history(path,[dict(report,frame_time_change_percent=99)])
            self.assertEqual(path.read_bytes(),before)

    def test_sweep_evidence_identity(self):
        from fps_runtime_comparison import fixed_sweep_evidence_id
        self.assertEqual(fixed_sweep_evidence_id(b"report"),fixed_sweep_evidence_id(b"report"))
        self.assertNotEqual(fixed_sweep_evidence_id(b"report"),fixed_sweep_evidence_id(b"report2"))
        for invalid in (b"", "report", None):
            with self.assertRaises(ValueError):
                fixed_sweep_evidence_id(invalid)

    def test_unique_sweep_artifacts(self):
        from fps_runtime_comparison import unique_fixed_sweep_artifacts
        self.assertEqual(unique_fixed_sweep_artifacts([b"a", b"b", b"a"]), [b"a", b"b"])
        self.assertEqual(unique_fixed_sweep_artifacts([]), [])
        with self.assertRaises(ValueError):
            unique_fixed_sweep_artifacts([b"a", b""])


    def test_ingest_fixed_sweep_artifacts(self):
        import json
        from fps_runtime_comparison import ingest_fixed_sweep_artifacts, fixed_sweep_evidence_id
        report = dict(mode="fixed camera, rendering only", order=["off","on","on","off"],
                      executable_sha256="a"*64, device="GPU", context="camera",
                      frames_per_run=360, baseline_flags=[], flags=["RETRO_FPS_A"],
                      rotation_metrics=[dict(setting=s,mean_ms=m) for s,m in
                                        zip(["off","on","on","off"],[10,12,12,10])],
                      baseline_ms_per_frame=10, lod_ms_per_frame=12,
                      frame_time_change_percent=20)
        raw = json.dumps(report).encode()
        other = json.dumps(report, indent=2).encode()
        result = ingest_fixed_sweep_artifacts([raw, raw, other])
        self.assertEqual(result["supplied_artifacts"], 3)
        self.assertEqual(result["exact_duplicates"], 1)
        self.assertEqual([r["artifact_sha256"] for r in result["records"]],
                         [fixed_sweep_evidence_id(raw), fixed_sweep_evidence_id(other)])
        self.assertEqual(result["records"][0]["experiment_id"],
                         result["records"][1]["experiment_id"])
        self.assertFalse(result["producer_authenticated"])
        self.assertFalse(result["promotion_authorized"])
        self.assertEqual(result["status"], "NOT_VERIFIED")
        for invalid in (b"", b"not-json", b"\\xff", raw[:-1]+b',"mode":"duplicate"}',
                        raw[:-1]+b',"extra":NaN}', b"x"*(1024*1024+1),
                        raw[:-1]+b',"extra":1e999}',
                        raw[:-1]+b',"extra":{"nested":-1e999}}',
                        json.dumps(dict(report, baseline_ms_per_frame=10**400)).encode()):
            with self.assertRaises(ValueError):
                ingest_fixed_sweep_artifacts([raw, invalid])
        with self.assertRaises(ValueError):
            ingest_fixed_sweep_artifacts([raw]*257)
