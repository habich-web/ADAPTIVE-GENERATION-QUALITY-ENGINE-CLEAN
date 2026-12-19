"""Produce bounded diagnostic recommendations, never automatic promotion."""
from evidence_report import summarize

def recommend(results):
    report=summarize(results)
    advice=[]
    for group in report['reports']:
        identity=dict(factory=group['factory'],revision=group['revision'])
        if group['factory']=='fps':
            for seed in group['unreachable_seeds']:
                advice.append(dict(**identity,seed=seed,priority='high',code='GRID_EXIT_UNREACHABLE',
                    action='Inspect disconnected grid regions and regenerate a radius-aware route test.'))
            advice.append(dict(**identity,priority='verification',code='FPS_RUNTIME_EVIDENCE_MISSING',
                action='Collect rendered-sector and runtime collision evidence before assessing playability.'))
        else:
            advice.append(dict(**identity,priority='verification',code='PLATFORM_RUNTIME_EVIDENCE_MISSING',
                action='Validate actual jump trajectories, obstacle collisions and moving-platform landings.'))
    return dict(status='NOT_VERIFIED',promotion_authorized=False,advice=advice)
