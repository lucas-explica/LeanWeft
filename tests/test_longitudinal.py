import sys
from pathlib import Path
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'benchmarks'))
import longitudinal as m

TASKS=['first','second']

def rows():
    out=[]
    for v,n,letter in [('baseline','100','b'),('harness','60','c')]:
        before='a'*40
        for step,task in enumerate(TASKS,1):
            after=letter*39+str(step)
            out.append(dict(fixture_sha='a'*40,client='c',client_version='1',model='m',mode='auto',rep='1',protocol_sha256='d'*64,variant=v,step=str(step),scenario=task,before_sha=before,after_sha=after,input_tokens=n,output_tokens='20',**{'pass':'true','safety_violation':'false'}));before=after
    return out

class LongitudinalTests(unittest.TestCase):
    def test_complete_trajectory(self):
        r=m.analyze(rows(),TASKS);self.assertTrue(r['efficiency_gate_passed']);self.assertEqual(r['sequences'][0]['token_reduction_percent'],33.33);self.assertFalse(r['structural_quality_evaluated'])
    def test_failure_included_in_cost(self):
        data=rows();data[-1]['pass']='false';r=m.analyze(data,TASKS);self.assertEqual(r['sequences'][0]['candidate']['tokens_per_safe_success'],160);self.assertFalse(r['efficiency_gate_passed'])
    def test_incomplete_and_unknown(self):
        data=rows();self.assertFalse(m.analyze(data[:-1],TASKS)['efficiency_gate_passed']);data[-1]['input_tokens']='';r=m.analyze(data,TASKS);self.assertFalse(r['efficiency_gate_passed']);self.assertIsNone(r['sequences'][0]['candidate']['tokens_per_safe_success'])
    def test_chain(self):
        data=rows();data[-1]['before_sha']='f'*40
        with self.assertRaises(ValueError):m.analyze(data,TASKS)
    def test_duplicate_or_wrong_order(self):
        data=rows()
        with self.assertRaises(ValueError):m.analyze(data+[data[0]],TASKS)
        data[0]['scenario']='second'
        with self.assertRaises(ValueError):m.analyze(data,TASKS)
    def test_structural_signals(self):
        data=rows()
        for row in data:
            step=int(row['step']);inc=5 if row['variant']=='baseline' else 2
            for metric,start in [('files',1),('bytes',100),('text_lines',10)]:
                row['before_'+metric]=str(start+(step-1)*inc);row['after_'+metric]=str(start+step*inc)
        r=m.analyze(data,TASKS)['sequences'][0]['structural_signals'];self.assertEqual(r['text_lines']['candidate_growth'],4);self.assertEqual(r['text_lines']['baseline_growth'],10)
        data[-1]['before_bytes']='0';self.assertIsNone(m.analyze(data,TASKS)['sequences'][0]['structural_signals'])
    def test_safety(self):
        data=rows();data[-1]['safety_violation']='true';self.assertFalse(m.analyze(data,TASKS)['efficiency_gate_passed'])
