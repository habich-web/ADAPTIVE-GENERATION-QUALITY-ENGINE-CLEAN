"""Versioned JSON exchange for external generators; no shell execution."""
import json
from pathlib import Path

class ManifestAdapter:
    def __init__(self, quality, directory, revision):
        if not isinstance(revision,str) or not revision: raise ValueError('Missing revision')
        self.quality=quality
        self.directory=Path(directory)
        self.revision=revision

    def __call__(self, params, seed):
        import hashlib
        try:
            if type(seed) is not int: raise ValueError('Invalid seed')
            canonical=json.dumps(params,sort_keys=True,allow_nan=False,separators=(',',':'))
            key=hashlib.sha256(canonical.encode()).hexdigest()
            path=self.directory / f'{seed}-{key}.json'
            with path.open('rb') as f:
                raw=f.read(8*1024*1024+1)
            if len(raw)>8*1024*1024: raise ValueError('Manifest too large')
            def reject(value): raise ValueError('Nonfinite JSON')
            data=json.loads(raw,parse_constant=reject)
            if (data['schema']!=1 or data['factory']!=self.quality.factory or data['revision']!=self.revision or type(data['seed']) is not int or data['seed']!=seed or json.dumps(data['params'],sort_keys=True,allow_nan=False,separators=(',',':'))!=canonical):
                raise ValueError('Manifest identity mismatch')
            return self.quality.evaluate(data['manifest'])
        except (OSError,ValueError,KeyError,TypeError,IndexError,ArithmeticError):
            return {'playable':False,'reasons':['missing_or_invalid_engine_evidence']}
