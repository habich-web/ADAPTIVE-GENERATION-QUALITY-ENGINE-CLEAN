"""Bounded, deterministic novelty archive for normalized level descriptors."""
import math, json, os, tempfile
from pathlib import Path

class DiversityArchive:
    def __init__(self, profile, features, capacity=256, neighbors=5):
        self.profile, self.features = profile, tuple(features)
        if not self.features or len(set(self.features)) != len(self.features) or capacity < 1 or neighbors < 1:
            raise ValueError('Invalid archive configuration')
        self.capacity, self.neighbors = capacity, neighbors
        self.entries = []

    def vector(self, descriptor):
        if set(descriptor) != set(self.features): raise ValueError('Descriptor mismatch')
        v = tuple(descriptor[k] for k in self.features)
        if any(type(x) not in (int,float) or not math.isfinite(x) or not 0 <= x <= 1 for x in v):
            raise ValueError('Invalid descriptor')
        return v

    def distance(self, a, b):
        return sum(abs(x-y) for x,y in zip(a,b))/len(self.features)

    def novelty(self, descriptor):
        v = self.vector(descriptor)
        if not self.entries: return 1.0
        if v in self.entries: return 0.0
        d = sorted(self.distance(v,e) for e in self.entries)[:self.neighbors]
        return sum(d)/len(d)

    def admit(self, descriptor, *, playable, quality, min_quality=.5, min_novelty=.05):
        v = self.vector(descriptor)
        if any(type(x) not in (int,float) or not math.isfinite(x) or not 0<=x<=1 for x in (quality,min_quality,min_novelty)):
            raise ValueError('Invalid quality threshold')
        if playable is not True or quality < min_quality or v in self.entries or self.novelty(descriptor)<min_novelty: return False
        self.entries.append(v)
        if len(self.entries)>self.capacity: self.entries.pop(0)
        return True

    def save(self,path):
        path=Path(path); fd,tmp=tempfile.mkstemp(dir=path.parent)
        try:
            with os.fdopen(fd,'w') as f:
                json.dump({'schema':1,'profile':self.profile,'features':self.features,'entries':self.entries},f,allow_nan=False)
                f.flush(); os.fsync(f.fileno())
            os.replace(tmp,path)
        finally:
            if os.path.exists(tmp): os.unlink(tmp)

    def load(self,path):
        d=json.loads(Path(path).read_text())
        if d['schema']!=1 or d['profile']!=self.profile or tuple(d['features'])!=self.features: raise ValueError('Incompatible archive')
        if any(len(v)!=len(self.features) for v in d['entries']): raise ValueError('Invalid vector length')
        entries=[self.vector(dict(zip(self.features,v))) for v in d['entries']]
        if len(entries)>self.capacity or len(set(entries))!=len(entries): raise ValueError('Invalid archive size or duplicates')
        self.entries=entries
