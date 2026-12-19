"""Compare measured FPS windows only under matching declared conditions."""
import math
from fps_device_context import parse_fps_device_context
from fps_runtime_csv import summarize_fps_csv

def compare_benchmarks(baseline,candidate,baseline_context,candidate_context):
    required={'hardware','scene','resolution','vsync','settings','seed'}
    if not isinstance(baseline_context,dict) or not isinstance(candidate_context,dict) or not required.issubset(baseline_context) or baseline_context!=candidate_context or any(baseline_context[k] is None or baseline_context[k]=='' for k in required):
        raise ValueError('matching benchmark conditions required')
    a,b=summarize_fps_csv(baseline),summarize_fps_csv(candidate)
    if min(a['elapsed_s'],b['elapsed_s'])<30:
        raise ValueError('at least 30 seconds per benchmark required')
    delta=100*(b['average_fps']/a['average_fps']-1)
    if not math.isfinite(delta):
        raise ValueError('nonfinite FPS change')
    rates={k:dict(baseline=a[k]/a['frames'],candidate=b[k]/b['frames']) for k in ('frames_over_33ms','frames_over_50ms')}
    return dict(baseline=a,candidate=b,fps_change_percent=delta,slow_frame_rates=rates,
                observed_fps_drop=delta<=-5,threshold_percent=5,
                status='NOT_VERIFIED',promotion_authorized=False)


def compare_device_captures(baseline, candidate, baseline_log, candidate_log):
    """Compare two CSV streams with their device logs, without authenticating them."""
    old = parse_fps_device_context(baseline_log)
    new = parse_fps_device_context(candidate_log)
    left, right = old['context'], new['context']
    differences = sorted(key for key in left if left[key] != right[key])
    if differences:
        raise ValueError('benchmark conditions differ: ' + ', '.join(differences))
    result = compare_benchmarks(baseline, candidate, left, right)
    result['context'] = dict(left)
    result['renderer_classification'] = old['renderer_classification']
    result['producer_authenticated'] = False
    result['hardware_acceleration_verified'] = False
    result['slow_frame_change_percentage_points'] = {
        key: 100 * (rate['candidate'] - rate['baseline'])
        for key, rate in result['slow_frame_rates'].items()
    }
    return result
