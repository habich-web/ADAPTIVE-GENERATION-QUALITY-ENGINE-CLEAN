"""Compare measured FPS windows only under matching declared conditions."""
from fps_runtime_csv import summarize_fps_csv

def compare_benchmarks(baseline,candidate,baseline_context,candidate_context):
    required={'hardware','scene','resolution','vsync','settings','seed'}
    if not isinstance(baseline_context,dict) or not isinstance(candidate_context,dict) or not required.issubset(baseline_context) or baseline_context!=candidate_context or any(baseline_context[k] is None or baseline_context[k]=='' for k in required):
        raise ValueError('matching benchmark conditions required')
    a,b=summarize_fps_csv(baseline),summarize_fps_csv(candidate)
    if min(a['elapsed_s'],b['elapsed_s'])<30:
        raise ValueError('at least 30 seconds per benchmark required')
    delta=100*(b['average_fps']/a['average_fps']-1)
    rates={k:dict(baseline=a[k]/a['frames'],candidate=b[k]/b['frames']) for k in ('frames_over_33ms','frames_over_50ms')}
    return dict(baseline=a,candidate=b,fps_change_percent=delta,slow_frame_rates=rates,
                observed_fps_drop=delta<=-5,threshold_percent=5,
                status='NOT_VERIFIED',promotion_authorized=False)
