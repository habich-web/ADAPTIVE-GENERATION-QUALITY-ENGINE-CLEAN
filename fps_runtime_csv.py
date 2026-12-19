"""Summarize actual sector benchmark windows without inventing percentiles."""
import csv
import math

def summarize_fps_csv(stream):
    rows=csv.DictReader(stream)
    required={'elapsed_s','frames','average_frame_ms','max_frame_ms','frames_over_33ms','frames_over_50ms'}
    if not required.issubset(rows.fieldnames or []):
        raise ValueError('missing benchmark columns')
    seconds=weighted=maximum=0.0
    frames=slow33=slow50=windows=0
    for row in rows:
        windows+=1
        if windows>10000: raise ValueError('too many windows')
        try:
            t,avg,peak=(float(row[k]) for k in ('elapsed_s','average_frame_ms','max_frame_ms'))
            n,a,b=(int(row[k]) for k in ('frames','frames_over_33ms','frames_over_50ms'))
        except (TypeError,ValueError,KeyError) as exc:
            raise ValueError('invalid benchmark window') from exc
        if not all(math.isfinite(x) for x in (t,avg,peak)) or not (t>0 and n>0 and 0<avg<=peak and 0<=b<=a<=n):
            raise ValueError('invalid benchmark window')
        seconds+=t
        frames+=n
        weighted+=avg*n
        maximum=max(maximum,peak)
        slow33+=a
        slow50+=b
    if not frames or not math.isfinite(seconds) or not math.isfinite(weighted):
        raise ValueError('empty or invalid benchmark')
    return dict(windows=windows,frames=frames,elapsed_s=seconds,average_fps=frames/seconds,
                average_frame_ms=weighted/frames,max_frame_ms=maximum,
                frames_over_33ms=slow33,frames_over_50ms=slow50,
                one_percent_low_fps=None,status='NOT_VERIFIED',promotion_authorized=False)
