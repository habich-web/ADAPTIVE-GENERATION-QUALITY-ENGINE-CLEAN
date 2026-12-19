"""Bounded screenshot decoding and reproducible visual comparisons."""
from pathlib import Path
from io import BytesIO
from hashlib import sha256
from visual import analyze_rgb
from PIL import Image

MAX_BYTES = 32 * 1024 * 1024
MAX_PIXELS = 16_000_000

def load_screenshot(path):
    with Path(path).open('rb') as f:
        raw = f.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError('screenshot too large')
    with Image.open(BytesIO(raw), formats=['PNG','JPEG','BMP']) as im:
        w,h = im.size
        if w*h > MAX_PIXELS or getattr(im,'n_frames',1) != 1:
            raise ValueError('unsupported screenshot dimensions or animation')
        if 'A' in im.getbands() or 'transparency' in im.info:
            raise ValueError('transparent screenshot requires explicit compositing')
        with im.convert('RGB') as rgb:
            rgb.thumbnail((1024,1024), Image.Resampling.BOX)
            return {'width':rgb.width,'height':rgb.height,'pixels':list(rgb.get_flattened_data())}, {'sha256':sha256(raw).hexdigest(),'original_size':[w,h]}

def inspect_screenshot(path):
    image, identity = load_screenshot(path)
    return {**identity, 'analysis_size':[image['width'],image['height']], 'metrics':analyze_rgb(**image)}

def compare_screenshots(baseline, candidate):
    a,b = inspect_screenshot(baseline),inspect_screenshot(candidate)
    if a['original_size'] != b['original_size']:
        raise ValueError('comparison requires matching resolutions')
    return {'baseline':a,'candidate':b,'delta':{k:b['metrics'][k]-v for k,v in a['metrics'].items() if isinstance(v,(int,float))},'new_warnings':sorted(set(b['metrics']['warnings'])-set(a['metrics']['warnings']))}

def attach_screenshot(manifest, path):
    image, _ = load_screenshot(path)
    return {**manifest,'image':image}
