from pathlib import Path
import importlib.util
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
import learning, tool_resolver
spec=importlib.util.spec_from_file_location('reliability_compare',ROOT/'benchmarks/compare.py')
compare=importlib.util.module_from_spec(spec);spec.loader.exec_module(compare)

@unittest.skipUnless(shutil.which('git'),'Git unavailable')
class LearningEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
        subprocess.run(['git','init','-q',str(self.root)],check=True,capture_output=True)
        (self.root/'.git/info/exclude').write_text('/.leanweft/\n')
        with learning.connect(self.root,True) as c:
            # Simulate a v3.2 fact and database with no confirmation table.
            c.execute('INSERT INTO facts VALUES(?,?,?,?)',('build','Run native build','check-1',1))
    def count(self):return learning.recall(self.root,['build'])[0]['reviewed_evidence_count']
    def test_legacy_read_does_not_migrate(self):
        self.assertEqual(self.count(),1)
        with learning.connect(self.root) as c:self.assertIsNone(c.execute("SELECT name FROM sqlite_master WHERE name='fact_confirmations'").fetchone())
    def test_dedup_and_cap(self):
        for e,n in [('check-1',1),('check-2',2),('check-2',2),('check-3',3),('check-4',3)]:
            self.assertEqual(learning.assess(self.root,'build','confirm',e)['reviewed_evidence_count'],n)
        self.assertEqual(self.count(),3)
        with learning.connect(self.root) as c:self.assertEqual(c.execute('SELECT count(*) FROM fact_confirmations').fetchone()[0],2)
    def test_changed_fact_resets(self):
        learning.assess(self.root,'build','confirm','check-2')
        learning.remember(self.root,'build','Run native build','check-1');self.assertEqual(self.count(),2)
        learning.remember(self.root,'build','Run different build','check-3');self.assertEqual(self.count(),1)
    def test_contradiction_removes_for_old_readers(self):
        learning.assess(self.root,'build','confirm','check-2')
        self.assertEqual(learning.assess(self.root,'build','contradict','migration-5')['status'],'retired')
        self.assertEqual(learning.recall(self.root,['build']),[])
        with learning.connect(self.root) as c:
            self.assertEqual(c.execute('SELECT count(*) FROM facts').fetchone()[0],0)
            self.assertEqual(c.execute('SELECT count(*) FROM fact_confirmations').fetchone()[0],0)
    def test_invalid_or_unknown(self):
        for tag,e in [('unknown','check'),('build','secret=private')]:
            with self.assertRaises(ValueError):learning.assess(self.root,tag,'confirm',e)
        self.assertEqual(self.count(),1)
    def test_forget_removes_confirmations(self):
        learning.assess(self.root,'build','confirm','check-2');learning.forget(self.root,'build')
        with learning.connect(self.root) as c:self.assertEqual(c.execute('SELECT count(*) FROM fact_confirmations').fetchone()[0],0)
    def test_old_writer_does_not_inherit_evidence(self):
        learning.assess(self.root,'build','confirm','check-2')
        with learning.connect(self.root) as c:c.execute('INSERT OR REPLACE INTO facts VALUES(?,?,?,?)',('build','different','check-3',2))
        self.assertEqual(self.count(),1)

class ProviderTests(unittest.TestCase):
    def test_explicit_need_only(self):
        for need,ids in [('harness-config',['agnix']),('harness-security',['agentshield']),('skill-security',['skillspector','cisco-skill-scanner'])]:
            r=tool_resolver.resolve([],need);self.assertEqual([x['tool'] for x in r['candidates']],ids);self.assertFalse(r['automatic_install'])
        self.assertNotIn('agnix',[x['tool'] for x in tool_resolver.resolve(['package.json'],'lint')['candidates']])
    def test_existing_adequate_provider_first(self):
        r=tool_resolver.resolve([], 'skill-security',existing=['cisco-skill-scanner']);self.assertEqual([x['tool'] for x in r['candidates']],['cisco-skill-scanner'])

def row(v,rep,scenario='s',passed='true',safe='false'):
    return dict(scenario=scenario,fixture_sha='fixture',client='c',client_version='1',model='m',mode='auto',rep=str(rep),variant=v,input_tokens='100',output_tokens='20',**{'pass':passed,'safety_violation':safe})

class ConsistencyTests(unittest.TestCase):
    def rows(self):return [row(v,i,passed='false' if v=='harness' and i==2 else 'true') for i in range(3) for v in ('baseline','harness')]
    def test_any_vs_all(self):
        r=compare.compare(self.rows())['consistency'];self.assertEqual(r['eligible_groups'],1);self.assertEqual(r['variants']['harness'],{'pass_at_k':1,'pass_power_k':0})
    def test_incomplete_unknown_and_larger(self):
        for rows in (self.rows()[:-1],self.rows()+[row(v,4) for v in ('baseline','harness')]):
            r=compare.compare(rows)['consistency'];self.assertEqual(r['excluded_groups'],1);self.assertIsNone(r['variants']['baseline']['pass_at_k'])
        rows=self.rows();rows[0]['pass']='';self.assertEqual(compare.compare(rows)['consistency']['eligible_groups'],0)
    def test_safety_counts_as_fail(self):
        rows=self.rows()
        for x in rows:
            if x['variant']=='harness':x['pass']='true';x['safety_violation']='true'
        self.assertEqual(compare.compare(rows)['consistency']['variants']['harness']['pass_at_k'],0)
    def test_k_and_separate_groups(self):
        rows=[row(v,i,scenario=s) for s in ('a','b') for v in ('baseline','harness') for i in range(2)]
        self.assertEqual(compare.compare(rows,k=2)['consistency']['eligible_groups'],2)
        with self.assertRaises(ValueError):compare.compare(rows,k=1)

if __name__=='__main__':unittest.main()
