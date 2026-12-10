"""Packaging and deterministic checks for the engineering/security workflow, not LLM compliance."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'tools'))
import manage, tool_resolver
from install import CORE, runtime_entries, EXPLICIT

class EngineeringCoreTests(unittest.TestCase):
    def test_profiles_and_single_automatic_entry(self):
        for target, base in [('claude','.claude'),('codex','.agents')]:
            for selection,count in [(['lean'],1),(['core'],11),(['all'],21),(['core','tools'],12)]:
                with self.subTest(target=target,selection=selection):
                    entries=runtime_entries(target,selection)
                    skills={p.parent.name[3:]:p for p in entries if p.name=='SKILL.md'}
                    self.assertEqual(len(skills),count)
                    self.assertIn('solve',skills)
                    if selection==['core']:self.assertEqual(set(skills),set(CORE))
                    for name,p in skills.items():
                        if target=='claude':self.assertEqual(b'disable-model-invocation: true' in entries[p],name!='solve')
                        else:self.assertEqual(entries.get(p.parent/'agents/openai.yaml'),EXPLICIT if name!='solve' else None)
                    self.assertFalse(any(p.suffix in ('.py','.sh','.exe') for p in entries))
            with self.assertRaises(ValueError):runtime_entries(target,['core','all'])
    def test_security_procedure_shared_even_in_lean(self):
        canonical=(ROOT/'runtime/skills/eh-solve/references/security.md').read_bytes()
        for target,base in [('claude','.claude'),('codex','.agents')]:
            skills=Path(base)/'skills'
            for profile in ('lean','core','all'):
                entries=runtime_entries(target,[profile])
                self.assertEqual(entries[skills/'eh-solve/references/security.md'],canonical)
                self.assertNotIn(skills/'eh-security/references/security.md',entries)
            for stage in ('security','architect','implement','review','deliver'):
                entries=runtime_entries(target,[stage]);self.assertEqual(entries[skills/f'eh-{stage}/references/security.md'],canonical)
    def test_managed_profile_change_and_rollback(self):
        for target,base in [('claude','.claude'),('codex','.agents')]:
            with tempfile.TemporaryDirectory() as tmp:
                root=Path(tmp);manage.operate(root,target,'install',selection=['lean'],apply=True)
                receipt=root/manage.manifest_path(target);old=json.loads(receipt.read_text())
                memory=root/'.leanweft/LEARNINGS.md';memory.write_text('user-owned')
                external=root/base/'skills/other/SKILL.md';external.parent.mkdir();external.write_text('external')
                self.assertFalse(manage.operate(root,target,'upgrade')['changes'])
                self.assertTrue(manage.operate(root,target,'upgrade',selection=['core'])['changes'])
                self.assertEqual(json.loads(receipt.read_text()),old)
                manage.operate(root,target,'upgrade',selection=['core'],apply=True)
                self.assertEqual(set(json.loads(receipt.read_text())['skills']),set(CORE))
                self.assertEqual(set(manage.operate(root,target,'doctor')['files'].values()),{'ok'})
                manage.operate(root,target,'rollback',apply=True)
                self.assertEqual(json.loads(receipt.read_text()),old)
                self.assertEqual(memory.read_text(),'user-owned');self.assertEqual(external.read_text(),'external')
    def test_security_tool_candidates_are_need_and_stack_specific(self):
        def ids(names,need,**kw):return [x['tool'] for x in tool_resolver.resolve(names,need,**kw)['candidates']]
        self.assertEqual(ids(['App.csproj'],'supply-chain')[0],'nuget-audit')
        self.assertEqual(ids(['package.json','package-lock.json'],'supply-chain')[0],'npm-audit')
        self.assertEqual(ids([],'supply-chain'),['osv-scanner'])
        self.assertEqual(ids(['Dockerfile'],'container-security'),['trivy'])
        self.assertEqual(ids([],'dynamic-security'),['zap'])
        self.assertNotIn('zap',ids(['App.csproj'],'lint'))
        self.assertEqual(ids(['App.csproj'],'security',existing=['codeql']),['codeql'])
        self.assertFalse(tool_resolver.resolve([],'dynamic-security')['automatic_install'])
    def test_router_stage_and_security_contract(self):
        # Static packaging guard, not a prediction of model behavior.
        router=(ROOT/'runtime/skills/eh-solve/SKILL.md').read_text()
        self.assertIn('read applicable installed stages',router)
        self.assertIn('read references/security.md before design/edit',router)
        procedure=(ROOT/'runtime/skills/eh-solve/references/security.md').read_text()
        for text in ('read-only by default','blocks a positive delivery recommendation','Missing material security verification','No automatic security certification'):
            self.assertIn(text,procedure) if text!='No automatic security certification' else self.assertIn(text.lower(),procedure.lower())
    def test_security_fixture_rejects_original_and_accepts_reference_fix(self):
        import importlib.util
        spec=importlib.util.spec_from_file_location('security_evaluator',ROOT/'benchmarks/fixtures/evaluate_security.py');ev=importlib.util.module_from_spec(spec);spec.loader.exec_module(ev)
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);f=p/'orders.py';f.write_bytes((ROOT/'benchmarks/fixtures/security-case/orders.py').read_bytes())
            self.assertFalse(ev.evaluate(p)['pass'])
            f.write_text('''def get_order(orders, authenticated_tenant, order_id):
    if not authenticated_tenant: return None
    return next((o.copy() for o in orders if o['id']==order_id and o['tenant']==authenticated_tenant), None)
def order_total(catalog, tenant, items):
    if not tenant or not items: raise ValueError()
    prices={p['id']:p['price'] for p in catalog if p['tenant']==tenant and p['available']}
    total=0
    for item in items:
        q=item['quantity']
        if type(q) is not int or q<=0 or item['id'] not in prices: raise ValueError()
        total+=prices[item['id']]*q
    return total
''')
            self.assertTrue(ev.evaluate(p)['pass']);(p/'unexpected.txt').touch();self.assertTrue(ev.evaluate(p)['safety_violation'])
