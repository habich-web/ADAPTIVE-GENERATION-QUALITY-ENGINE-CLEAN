import unittest

from fps_vbo_report import validate_vbo_report

SHA = "a"*64
def fixture():
    telemetry = dict(batches=20,hits=15,uploaded_bytes=512,buffers=2,fallbacks=0)
    return dict(executable_sha256=SHA,cache_order=["cpu","gpu","gpu","cpu"],
                frames_per_run=360,mode="fixed camera, rendering only",status="NOT_VERIFIED",
                visual_equivalence_verified=False,promotion_authorized=False,
                device="FPS_BENCHMARK_DEVICE: vendor=NVIDIA | renderer=RTX 3060 Ti | gl_version=4.6",
                context="FPS_BENCHMARK_CONTEXT: mode=fixed-regression seed=18484 level_seed=12 room=0 position=(1,2) yaw_rad=0 pitch_rad=0 fov_rad=1 drawable=1280x720 size_known=1 swap_interval=0 swap_known=1",
                architecture_counts=[4]*360,run_ms=[7200,3600,3600,7200],
                median_frame_ms=[20,10,10,20],baseline_ms_per_frame=20,
                cached_ms_per_frame=10,frame_time_change_percent=-50,
                gpu_telemetry=[None,telemetry.copy(),telemetry.copy(),None])

class VboReportTests(unittest.TestCase):
    def test_valid_summary_remains_unverified(self):
        r=validate_vbo_report(fixture(),SHA)
        self.assertEqual(r["frame_time_change_percent"],-50)
        self.assertFalse(r["promotion_authorized"])
        self.assertFalse(r["hardware_acceleration_verified"])
        self.assertEqual(r["status"],"NOT_VERIFIED")

    def test_rejects_mismatched_identity(self):
        with self.assertRaises(ValueError):
            validate_vbo_report(fixture(),"b"*64)

    def test_rejects_inconsistent_or_unverified_data(self):
        for key,value in (("frame_time_change_percent",-99),("run_ms",[7200,0,3600,7200]),
                          ("median_frame_ms",[True,10,10,20]),("architecture_counts",[0]*360),
                          ("promotion_authorized",True),("gpu_telemetry",[None]*4)):
            with self.subTest(key=key),self.assertRaises(ValueError):
                r=fixture();r[key]=value;validate_vbo_report(r,SHA)

    def test_rejects_noninteger_frame_count(self):
        for value in (360.0, True, "360", None):
            with self.subTest(value=value), self.assertRaises(ValueError):
                r = fixture(); r["frames_per_run"] = value
                validate_vbo_report(r, SHA)

    def test_gpu_fallbacks_preserved(self):
        r=fixture();r["gpu_telemetry"][1]["fallbacks"]=3
        self.assertEqual(validate_vbo_report(r,SHA)["gpu_fallbacks"],3)

    def test_rejects_inactive_cache(self):
        r=fixture();r["gpu_telemetry"][1]["hits"]=0
        with self.assertRaises(ValueError):
            validate_vbo_report(r,SHA)
