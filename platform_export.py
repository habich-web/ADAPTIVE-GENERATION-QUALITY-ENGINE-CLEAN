"""Static platform evidence bridge; upward-positive coordinates."""
import hashlib,json,os,tempfile
from pathlib import Path
from analyzers import number
from visual import analyze_rgb
FEATURES=('platform_count','height_variation','obstacle_density','challenge_variation')

def convert(raw):
    p=raw['platforms']; obs=raw['obstacles']
    if not 1<=len(p)<=256 or len(obs)>256: raise ValueError('geometry budget')
    ids=set(); platforms=[]; obstacles=[]
    for r in p:
        i=r['id']
        if not isinstance(i,str) or not i or i in ids or r['moving'] is not False: raise ValueError('unsupported platform')
        ids.add(i)
        q={k:number(r[k]) for k in ('left','right','y','challenge','reward')}
        if q['left']>=q['right'] or not 0<=q['challenge']<=1 or not 0<=q['reward']<=1: raise ValueError('invalid platform')
        platforms.append(dict(q,id=i))
    for r in obs:
        q={k:number(r[k]) for k in ('left','right','bottom','top')}
        if q['left']>=q['right'] or q['bottom']>=q['top']: raise ValueError('invalid obstacle')
        obstacles.append(q)
    if raw['start'] not in ids or raw['goal'] not in ids: raise ValueError('unknown endpoint')
    physics={k:number(raw[k]) for k in ('gravity','jump_speed','horizontal_speed')}
    if min(physics.values())<=0: raise ValueError('invalid physics')
    level=dict(physics,platforms=platforms,obstacles=obstacles,start=raw['start'],goal=raw['goal'])
    image=raw['image']; analyze_rgb(**image)
    heights=[r['y'] for r in platforms]; loads=[r['challenge'] for r in platforms]
    descriptor=dict(platform_count=len(p)/256,height_variation=min(1,(max(heights)-min(heights))/(physics['jump_speed']**2/(2*physics['gravity']))),obstacle_density=len(obs)/256,challenge_variation=max(loads)-min(loads))
    return dict(level=level,image=image,descriptor=descriptor)

def export(raw, directory, revision, params, seed):
    if type(seed) is not int or not isinstance(revision,str) or not revision: raise ValueError('invalid identity')
    canonical=json.dumps(params,sort_keys=True,allow_nan=False,separators=(',',':'))
    key=hashlib.sha256(canonical.encode()).hexdigest()
    data=dict(schema=1,factory='platform',revision=revision,params=params,seed=seed,manifest=convert(raw))
    payload=json.dumps(data,allow_nan=False,separators=(',',':')).encode()
    if len(payload)>8*1024*1024: raise ValueError('manifest too large')
    path=Path(directory)/f'{seed}-{key}.json'; fd,tmp=tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd,'wb') as f: f.write(payload); f.flush(); os.fsync(f.fileno())
        os.replace(tmp,path)
    finally:
        if os.path.exists(tmp): os.unlink(tmp)
    return path
