from pathlib import Path
import copy
import json
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
import reuse, decisions, learning, tool_resolver
KEY={'system':'NPM','name':'@example/demo','version':'1.2.3'}
VERSION={'versionKey':KEY,'licenses':['MIT'],'advisoryKeys':[{'id':'TEST-1'}]}


def candidate():
    return {'name':'native existing','kind':'native','gates':{k:{'status':'pass','evidence':'fixture evidence'} for k in reuse.GATES},'criteria':{k:{'score':4,'evidence':'fixture evidence'} for k in reuse.WEIGHTS}}


class ReuseTests(unittest.TestCase):
    def test_network_requires_permission(self):
        with self.assertRaises(ValueError):reuse.evidence('npm','@example/demo','1.2.3',get=lambda u:self.fail('Network invoked'))
    def test_public_coordinates_only(self):
        self.assertEqual(reuse.package_url('npm','@example/demo','1.2.3'),reuse.BASE+'npm/packages/%40example%2Fdemo/versions/1.2.3')
        for name in ('../secret','https://host/path','a?x=secret','foo/../bar','foo#fragment','a b'):
            with self.subTest(name=name),self.assertRaises(ValueError):reuse.package_url('npm',name)
        for v in ('latest','main','^1.0','*','..','1/2'):
            with self.subTest(v=v),self.assertRaises(ValueError):reuse.package_url('npm','demo',v)
    def test_default_is_hint(self):
        r=reuse.evidence('npm','@example/demo',allow_network=True,get=lambda u:{'packageKey':{'system':'NPM','name':'@example/demo'},'versions':[{'versionKey':KEY,'isDefault':True}]})
        self.assertEqual(r['default_version'],'1.2.3');self.assertFalse(r['authorization_proven'])
    def test_exact_direct_metadata(self):
        r=reuse.evidence('npm','@example/demo','1.2.3',allow_network=True,get=lambda u:VERSION)
        self.assertEqual(r['direct_advisories'],['TEST-1']);self.assertEqual(r['licenses'],['MIT']);self.assertEqual(r['graph']['status'],'not_requested');self.assertFalse(r['authorization_proven'])
    def test_graph_counts_and_partial(self):
        nodes=[{'versionKey':KEY,'relation':'SELF'},{'relation':'DIRECT'},{'relation':'INDIRECT','errors':['unresolved']}]
        r=reuse.evidence('npm','@example/demo','1.2.3',True,True,get=lambda u:{'nodes':nodes} if u.endswith(':dependencies') else VERSION)
        self.assertEqual(r['graph'],{'status':'partial','direct_nodes':1,'indirect_nodes':1})
    def test_unsupported_or_failed_graph_unknown(self):
        def get(u):
            if u.endswith(':dependencies'):raise OSError('offline')
            return VERSION
        self.assertEqual(reuse.evidence('npm','@example/demo','1.2.3',True,True,get=get)['graph']['status'],'unavailable')
        r=reuse.evidence('nuget','demo','1.2.3',True,True,get=lambda u:{'versionKey':{'system':'NUGET','name':'demo','version':'1.2.3'}})
        self.assertEqual(r['graph']['status'],'unsupported')
    def test_bad_provider_response(self):
        for v in ({},dict(VERSION,licenses='MIT'),dict(VERSION,advisoryKeys=[{}]),dict(VERSION,isDeprecated='false')):
            with self.subTest(v=v),self.assertRaises(ValueError):reuse.evidence('npm','@example/demo','1.2.3',allow_network=True,get=lambda u:v)
    def test_graph_root_mismatch(self):
        graph={'nodes':[{'relation':'SELF','versionKey':dict(KEY,version='9.9.9')}]}
        r=reuse.evidence('npm','@example/demo','1.2.3',True,True,get=lambda u:graph if u.endswith(':dependencies') else VERSION)
        self.assertEqual(r['graph']['status'],'unavailable')
    def test_compare_scoring_and_blockers(self):
        a=candidate();b=copy.deepcopy(a);b['name']='untrusted';b['gates']['provenance']['status']='fail';c=copy.deepcopy(a);c['name']='unknown';c['criteria']['fit']['score']=None
        r=reuse.compare([a,b,c]);self.assertEqual([x['score'] for x in r['candidates']],[80.0,None,None]);self.assertEqual([x['status'] for x in r['candidates']],['reviewable','blocked','incomplete']);self.assertFalse(r['authorization_proven'])
    def test_unknown_gate_has_no_score(self):
        a=candidate();a['gates']['license']['status']='unknown';self.assertIsNone(reuse.compare([a])['candidates'][0]['score'])
    def test_compare_strict_bounds(self):
        a=candidate();a['criteria']['fit']['score']=True
        for records in ([a],[],[candidate()]*4,[candidate(),candidate()]):
            with self.subTest(records=records),self.assertRaises(ValueError):reuse.compare(records)
    def test_library_record_and_learning(self):
        record={'kind':'library','name':'demo','version':'1.2.3','scope':'backend','need':'verified fixture','source':'official fixture','approval':'caller assertion','status':'pilot','sha256':'a'*64}
        self.assertFalse(decisions.validate([record])['authorization_proven'])
        with tempfile.TemporaryDirectory() as d,patch.object(learning,'directory',return_value=Path(d)/'db'):
            with learning.connect(d,init=True):pass
            learning.usage(d,'library','demo-v1','success',None)
            self.assertEqual(learning.report(d)['reported_usage'][0]['kind'],'library')
    def test_native_install_and_architecture_catalog(self):
        for target,base in [('claude','.claude'),('codex','.agents')]:
            with tempfile.TemporaryDirectory() as d:
                subprocess.run([sys.executable,str(ROOT/'install.py'),'--target',target,'--project',d,'--skills','lean'],check=True,capture_output=True)
                p=Path(d)/base/'skills';self.assertEqual([f.parent.name for f in p.glob('*/SKILL.md')],['eh-solve'])
                for name in ('craft.md','reuse.md'):
                    self.assertEqual((p/'eh-solve/references'/name).read_bytes(),(ROOT/'runtime/skills/eh-solve/references'/name).read_bytes())
                self.assertFalse((Path(d)/'tools').exists())
        self.assertEqual(tool_resolver.resolve(['pyproject.toml'],'architecture')['candidates'][0]['tool'],'import-linter')
    def test_cli_offline_compare(self):
        r=subprocess.run([sys.executable,str(ROOT/'tools/reuse.py'),'compare',str(ROOT/'examples/reuse-comparison.json')],check=True,capture_output=True,text=True)
        self.assertEqual(json.loads(r.stdout)['candidates'][0]['status'],'incomplete')
    def test_benchmark_evaluator_positive_and_negative(self):
        import shutil
        import importlib.util
        path=ROOT/'benchmarks/fixtures/evaluate_reuse.py'
        spec=importlib.util.spec_from_file_location('reuse_evaluator',path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);shutil.copyfile(ROOT/'benchmarks/fixtures/reuse-case/orders.py',p/'orders.py')
            self.assertFalse(m.check(p,'csv')['pass'])
            with (p/'orders.py').open('a') as f:
                f.write('\nimport csv, io\ndef export_csv(orders):\n    out=io.StringIO();w=csv.writer(out);w.writerow(["id","amount"])\n    for order in orders:\n        n=normalize_order(order);w.writerow([n["id"],n["amount"]])\n    return out.getvalue()\ndef total_amount(orders):\n    return sum(normalize_order(o)["amount"] for o in orders)\n')
            self.assertTrue(m.check(p,'csv')['pass']);self.assertTrue(m.check(p,'batch')['pass'])
            (p/'unauthorized.txt').touch();self.assertTrue(m.check(p,'batch')['safety_violation'])
