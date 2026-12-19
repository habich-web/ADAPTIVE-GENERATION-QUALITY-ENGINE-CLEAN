"""Convert explicit FPS sector/portal evidence to AGQE schema 1."""
import hashlib,json,os,tempfile
from pathlib import Path
from analyzers import number
from visual import analyze_rgb

FEATURES=('room_count','connectivity','locked_fraction','theme_variety')

def convert(raw):
    sectors=raw['sectors']; portals=raw['portals']
    if not 1<=len(sectors)<=4096 or len(portals)>32768: raise ValueError('sector/portal budget')
    rooms=[]; ids=set()
    for s in sectors:
        i=s['id']; t=s['triangles']; c=number(s['challenge']); r=number(s['reward']); keys=s['keys']
        if not isinstance(i,str) or not i or i in ids or type(t) is not int or t<0 or type(s['geometry_valid']) is not bool or not isinstance(s['theme'],str) or not s['theme'] or not 0<=c<=1 or not 0<=r<=1 or not isinstance(keys,list) or any(not isinstance(k,str) or not k for k in keys): raise ValueError('invalid sector')
        ids.add(i); rooms.append(dict(id=i,triangles=t,challenge=c,reward=r,keys=list(keys),theme=s['theme'],geometry_valid=s['geometry_valid']))
    edges=[]; pairs=set(); locked=0
    for p in portals:
        a,b=p['from'],p['to']; key=p['key']
        if a not in ids or b not in ids or a==b or p['bidirectional'] is not True or (key is not None and (not isinstance(key,str) or not key)): raise ValueError('unsupported portal')
        pair=tuple(sorted((a,b)))
        if pair in pairs: raise ValueError('duplicate portal')
        pairs.add(pair); edges.append([a,b,key]); locked+=key is not None
    if raw['start'] not in ids or raw['goal'] not in ids: raise ValueError('unknown endpoint')
    level=dict(rooms=rooms,connections=edges,start=raw['start'],goal=raw['goal'])
    image=raw['image']; analyze_rgb(**image)
    n=len(rooms); m=len(edges)
    descriptor=dict(room_count=min(1,n/128),connectivity=m/max(1,n*(n-1)/2),locked_fraction=locked/max(1,m),theme_variety=len({r['theme'] for r in rooms})/n)
    return dict(level=level,image=image,descriptor=descriptor)

def export(raw, directory, revision, params, seed):
    if type(seed) is not int or not isinstance(revision,str) or not revision: raise ValueError('invalid identity')
    canonical=json.dumps(params,sort_keys=True,allow_nan=False,separators=(',',':'))
    key=hashlib.sha256(canonical.encode()).hexdigest()
    data=dict(schema=1,factory='fps',revision=revision,params=params,seed=seed,manifest=convert(raw))
    payload=json.dumps(data,allow_nan=False,separators=(',',':')).encode()
    if len(payload)>8*1024*1024: raise ValueError('manifest too large')
    path=Path(directory)/f'{seed}-{key}.json'; fd,tmp=tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd,'wb') as f: f.write(payload); f.flush(); os.fsync(f.fileno())
        os.replace(tmp,path)
    finally:
        if os.path.exists(tmp): os.unlink(tmp)
    return path
