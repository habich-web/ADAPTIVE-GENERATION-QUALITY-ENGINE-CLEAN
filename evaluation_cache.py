"""Experiment-local LRU for explicitly deterministic search adapters."""
from collections import OrderedDict
from copy import deepcopy
import json

class EvaluationCache:
    def __init__(self, adapter, revision, capacity=256):
        if not isinstance(revision,str) or not revision or type(capacity) is not int or not 1<=capacity<=4096:
            raise ValueError('invalid cache configuration')
        self.adapter=adapter; self.revision=revision; self.capacity=capacity
        self.entries=OrderedDict(); self.hits=0; self.misses=0

    def __call__(self, params, seed):
        key=json.dumps([self.revision,params,seed],sort_keys=True,allow_nan=False)
        if key in self.entries:
            self.hits+=1; self.entries.move_to_end(key)
            return deepcopy(self.entries[key])
        self.misses+=1
        result=self.adapter(dict(params),seed)
        self.entries[key]=deepcopy(result)
        if len(self.entries)>self.capacity: self.entries.popitem(last=False)
        return result
