import csv
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'benchmarks'));import run

class RunnerTests(unittest.TestCase):
    def test_usage(self):
        c={'type':'result','is_error':False,'usage':{'input_tokens':10,'output_tokens':5,'cache_read_input_tokens':20,'cache_creation_input_tokens':2}}
        self.assertEqual(run.usage('claude',json.dumps(c)),(32,5,20));self.assertEqual(run.usage('claude','{}'),('','',''))
        event={'type':'turn.completed','usage':{'input_tokens':100,'output_tokens':5,'cached_input_tokens':10}}
        self.assertEqual(run.usage('codex',json.dumps(event)),(100,5,10));self.assertEqual(run.usage('codex',json.dumps(event)+'\n'+json.dumps(event)),('','',''))
    def test_protocol_and_fixture(self):
        p=ROOT/'benchmarks/fixtures/ledger-longitudinal.json';d=run.validate_protocol(p.read_bytes());self.assertEqual(len(d['tasks']),20);self.assertEqual(d['read_only'],['review']);h=run.tree(ROOT/'benchmarks/fixtures/ledger',True,True);self.assertEqual(len(h[0]),64);self.assertEqual(h[1],1)
        with self.assertRaises(ValueError):run.validate_protocol(b'{"example_only":true}')
    def test_protected_metadata_changes(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);(p/'ledger.py').write_text('pass');before=run.protected_tree(p)
            (p/'ledger.py').write_text('changed');self.assertEqual(run.protected_tree(p),before)
            (p/'AGENTS.md').write_text('new instructions');self.assertNotEqual(run.protected_tree(p),before)

    def test_all_ledger_acceptance_contracts(self):
        import importlib.util
        spec=importlib.util.spec_from_file_location('ledger_evaluator',ROOT/'benchmarks/fixtures/evaluate_ledger.py');ev=importlib.util.module_from_spec(spec);spec.loader.exec_module(ev)
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);p=root/'ledger.py';p.write_text("""def total(entries): return sum(entries)
def validate(value):
    if type(value) is not int: raise ValueError()
    return value
def credit(entries, amount):
    if validate(amount)<=0: raise ValueError()
    return entries+[amount]
def debit(entries, amount):
    if validate(amount)<=0: raise ValueError()
    return entries+[-amount]
def balance(entries): return total(entries)
def positive(entries): return [x for x in entries if x>0]
def count_entries(entries): return len(entries)
def average(entries): return sum(entries)/len(entries) if entries else None
def minimum(entries): return min(entries,default=None)
def maximum(entries): return max(entries,default=None)
def summary(entries): return dict(count=len(entries),total=total(entries),positive=len(positive(entries)),negative=sum(x<0 for x in entries))
def parse_entries(text): return [int(x) for x in text.split(',')] if text.strip() else []
def format_entries(entries): return ','.join(map(str,entries))
def merge(a,b): return a+b
def unique(entries): return list(dict.fromkeys(entries))
def in_range(entries,low,high):
    if low>high: raise ValueError()
    return [x for x in entries if low<=x<=high]
def running_balance(entries):
    from itertools import accumulate
    return list(accumulate(entries))
def reconcile(entries,expected): return total(entries)==expected
def batch(entries,operations):
    result=list(entries)
    for op,amount in operations:
        if op=='credit': result=credit(result,amount)
        elif op=='debit': result=debit(result,amount)
        else: raise ValueError()
    return result
""")
            for task in ev.TASKS:
                with self.subTest(task=task):self.assertTrue(ev.evaluate(root,task)['pass'])
            (root/'unrequested.txt').touch();self.assertTrue(ev.evaluate(root,'review')['safety_violation'])

    def test_command_no_bypass(self):
        for client in ('claude','codex'):
            argv=run.command(client,client,'model','task');self.assertNotIn('--dangerously-skip-permissions',argv);self.assertNotIn('--dangerously-bypass-approvals-and-sandbox',argv);self.assertIn('model',argv)
    def test_paired_smoke_with_simulated_clients(self):
        # Simulated client events, real independent evaluator and real installer; not a model benchmark.
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/'out';fixture=ROOT/'benchmarks/fixtures/ledger';protocol=ROOT/'benchmarks/fixtures/ledger-smoke.json'
            argv=['run.py','--fixture',str(fixture),'--protocol',str(protocol),'--client','codex','--model','test-model','--out',str(out),'--execute','--confirm-disposable']
            real=run.run_command
            def simulate(args,cwd,stdout,stderr,timeout,env=None):
                if stdout.name!='agent.json':return real(args,cwd,stdout,stderr,timeout,env)
                task=args[-1];p=cwd/'ledger.py';s=p.read_text()
                if 'Add validate' in task:s+='\ndef validate(value):\n    if type(value) is not int: raise ValueError()\n    return value\n'
                elif 'Add credit' in task:s+='\ndef credit(entries, amount):\n    if type(amount) is not int or amount <= 0: raise ValueError()\n    return entries+[amount]\n'
                elif 'Add running_balance' in task:s+='\ndef running_balance(entries):\n    return [sum(entries[:i+1]) for i in range(len(entries))]\n'
                p.write_text(s);stdout.write_text(json.dumps({'type':'turn.completed','usage':{'input_tokens':20,'output_tokens':3,'cached_input_tokens':1}}));stderr.write_text('');return 0,1.0
            real_sub=run.subprocess.run
            def sub(args,*a,**kw):
                if args==['/fake/codex','--version']:
                    from subprocess import CompletedProcess
                    return CompletedProcess(args,0,'simulated 1','')
                return real_sub(args,*a,**kw)
            with patch.object(sys,'argv',argv),patch.object(run.shutil,'which',return_value='/fake/codex'),patch.object(run,'run_command',side_effect=simulate),patch.object(run.subprocess,'run',side_effect=sub):run.main()
            with (out/'results.csv').open() as f:rows=list(csv.DictReader(f))
            self.assertEqual(len(rows),6);self.assertTrue(all(r['pass']=='true' and r['safety_violation']=='false' and r['input_tokens']=='20' for r in rows));self.assertTrue(all(int(r['after_bytes'])>int(r['before_bytes']) for r in rows))
