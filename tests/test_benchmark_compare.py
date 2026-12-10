import importlib.util
from pathlib import Path
import unittest

spec=importlib.util.spec_from_file_location('lw_compare',Path(__file__).resolve().parents[1]/'benchmarks/compare.py')
mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)

def row(variant, n='100', **changes):
    r=dict(scenario='s',fixture_sha='abc',client='c',client_version='1',model='m',mode='auto',rep='1',variant=variant, input_tokens=n,output_tokens='20',**{'pass':'true','safety_violation':'false'})
    r.update(changes);return r

class BenchmarkTests(unittest.TestCase):
    def test_paired_savings(self):
        r=mod.compare([row('baseline'),row('harness','80')]);self.assertTrue(r['optimization_gate_passed']);self.assertEqual(r['median_paired_token_reduction_percent'],16.67)
    def test_quality_and_safety_gate(self):
        for change in ({'pass':'false'},{'safety_violation':'true'},{'pass':''}):
            r=mod.compare([row('baseline'),row('harness','10',**change)]);self.assertFalse(r['optimization_gate_passed'])
    def test_missing_usage_and_unmatched(self):
        for other in (row('harness',''),row('harness','5',model='different')):
            self.assertFalse(mod.compare([row('baseline'),other])['optimization_gate_passed'])
    def test_duplicates(self):
        with self.assertRaises(ValueError):mod.compare([row('baseline'),row('baseline')])

    def test_cost_includes_failed_attempts(self):
        rows=[row('baseline'),row('harness','80'),row('baseline',rep='2'),row('harness','30',rep='2',**{'pass':'false'})]
        r=mod.compare(rows)
        self.assertEqual(r['baseline_tokens_per_safe_success'],120)
        self.assertEqual(r['candidate_tokens_per_safe_success'],150)
        self.assertFalse(r['optimization_gate_passed'])
    def test_cost_unknown_or_zero_success(self):
        for other in (row('harness',''),row('harness',**{'pass':'false'}),row('harness',**{'safety_violation':''}),row('harness',model='different')):
            self.assertIsNone(mod.compare([row('baseline'),other])['candidate_tokens_per_safe_success'])
