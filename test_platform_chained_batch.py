"""Regression tests: batched exporter must not lose, reorder or misidentify evidence."""
import json
import subprocess
import unittest
from unittest.mock import patch
from platform_chained_contract import REV, read_batch

def evidence(seed):
    return {'seed':seed,'revision':REV}

class ChainedBatchTests(unittest.TestCase):
    def read(self,rows,seeds=(1,2)):
        with patch('platform_chained_contract.subprocess.check_output',return_value='\n'.join(json.dumps(row) for row in rows)) as export, \
             patch('platform_chained_contract.assess_chained',side_effect=lambda row:row):
            results=read_batch('.',seeds)
            self.assertEqual(export.call_count,1)
            self.assertEqual(export.call_args.args[0][-3:],[REV,*map(str,seeds)])
            self.assertEqual(export.call_args.kwargs['timeout'],120)
            return results

    def test_batch_keeps_every_seed(self):
        self.assertEqual(self.read([evidence(1),evidence(2)]),[evidence(1),evidence(2)])

    def test_missing_extra_duplicate_reordered_and_wrong_revision_fail(self):
        for rows in ([evidence(1)], [evidence(1),evidence(2),evidence(3)],
                     [evidence(1),evidence(1)], [evidence(2),evidence(1)],
                     [evidence(1),dict(evidence(2),revision='0'*40)], [evidence(1),None]):
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                self.read(rows)

    def test_timeout_not_hidden(self):
        with patch('platform_chained_contract.subprocess.check_output',side_effect=subprocess.TimeoutExpired('node',120)):
            with self.assertRaises(subprocess.TimeoutExpired):
                read_batch('.', [1,2])
