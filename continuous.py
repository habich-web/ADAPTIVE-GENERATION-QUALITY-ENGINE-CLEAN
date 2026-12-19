"""Durable bounded cycle queue. Interrupted cycles require explicit recovery."""
import json

class CycleQueue:
    def __init__(self, experiment):
        self.db = experiment.db
        with self.db:
            self.db.execute('CREATE TABLE IF NOT EXISTS cycles (id INTEGER PRIMARY KEY, payload TEXT NOT NULL, cost INTEGER NOT NULL, state TEXT NOT NULL, result TEXT)')
    def enqueue(self, payload, cost):
        if type(cost) is not int or cost <= 0: raise ValueError('Invalid cost')
        encoded=json.dumps(payload,allow_nan=False,sort_keys=True)
        with self.db:
            return self.db.execute("INSERT INTO cycles(payload,cost,state) VALUES (?,?,'pending')",(encoded,cost)).lastrowid
    def recover(self):
        with self.db:
            return self.db.execute("UPDATE cycles SET state='interrupted' WHERE state='running'").rowcount
    def run(self, worker, budget):
        if type(budget) is not int or budget < 0: raise ValueError('Invalid budget')
        spent=0
        while True:
            with self.db:
                self.db.execute('BEGIN IMMEDIATE')
                row=self.db.execute("SELECT id,payload,cost FROM cycles WHERE state='pending' ORDER BY id LIMIT 1").fetchone()
                if not row or row[2]>budget-spent: return spent
                i,payload,cost=row
                self.db.execute("UPDATE cycles SET state='running' WHERE id=?",(i,))
            spent+=cost
            try:
                result=json.dumps(worker(json.loads(payload)),allow_nan=False)
            except Exception as exc:
                state,result='failed',json.dumps({'error':type(exc).__name__})
            else: state='completed'
            with self.db:
                self.db.execute('UPDATE cycles SET state=?,result=? WHERE id=? AND state=\'running\'',(state,result,i))
    def records(self):
        return self.db.execute('SELECT id,cost,state,result FROM cycles ORDER BY id').fetchall()
