"""Transactional parameter history backed by the persistent experiment journal."""
import json
import math

class ParameterHistory:
    def __init__(self, experiment, initial):
        self.experiment = experiment
        self.db = experiment.db
        initial = self._encode(initial)
        with self.db:
            self.db.execute('BEGIN IMMEDIATE')
            self.db.execute('CREATE TABLE IF NOT EXISTS parameter_history (id INTEGER PRIMARY KEY, params TEXT NOT NULL, report_id INTEGER UNIQUE, action TEXT NOT NULL)')
            row = self.db.execute('SELECT params FROM parameter_history ORDER BY id LIMIT 1').fetchone()
            if row is None:
                self.db.execute('INSERT INTO parameter_history(params,action) VALUES (?,?)', (initial,'initial'))
            elif row[0] != initial:
                raise ValueError('Initial parameters differ from journal')

    def _encode(self, params):
        bounds = self.experiment.engine.bounds
        if set(params) != set(bounds) or any(type(params[k]) not in (int,float) or not math.isfinite(params[k]) or not lo <= params[k] <= hi for k,(lo,hi) in bounds.items()):
            raise ValueError('Invalid parameters')
        return json.dumps({k:float(v) for k,v in params.items()}, sort_keys=True, allow_nan=False)

    def current(self):
        row = self.db.execute('SELECT id,params FROM parameter_history ORDER BY id DESC LIMIT 1').fetchone()
        return row[0],json.loads(row[1])

    def promote(self, report_id, *, expected_version):
        with self.db:
            self.db.execute('BEGIN IMMEDIATE')
            version, current = self.current()
            if version != expected_version:
                raise ValueError('Stale version')
            row = self.db.execute('SELECT report FROM reports WHERE id=?',(report_id,)).fetchone()
            if not row:
                raise ValueError('Unknown report')
            report = json.loads(row[0])
            if report['decision']['accepted'] is not True or report['decision']['reason'] != 'improved':
                raise ValueError('Rejected experiment')
            if self._encode(report['baseline_params']) != self._encode(current):
                raise ValueError('Baseline mismatch')
            candidate = self._encode(report['candidate_params'])
            if candidate == self._encode(current):
                raise ValueError('No parameter change')
            if self.db.execute('SELECT 1 FROM parameter_history WHERE report_id=?',(report_id,)).fetchone():
                raise ValueError('Report already applied')
            self.db.execute('INSERT INTO parameter_history(params,report_id,action) VALUES (?,?,?)',(candidate,report_id,'promote'))
        return self.current()

    def rollback(self, target_version, *, expected_version):
        with self.db:
            self.db.execute('BEGIN IMMEDIATE')
            version,_ = self.current()
            if version != expected_version or target_version >= version:
                raise ValueError('Invalid rollback version')
            row = self.db.execute('SELECT params FROM parameter_history WHERE id=?',(target_version,)).fetchone()
            if not row:
                raise ValueError('Unknown rollback target')
            self.db.execute('INSERT INTO parameter_history(params,action) VALUES (?,?)',(row[0],f'rollback:{target_version}'))
        return self.current()
