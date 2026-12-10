from pathlib import Path
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
import learning, task_check, skills_cli, skill_review

class LearningIntegration(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)/'project';self.root.mkdir()
    def tearDown(self):self.tmp.cleanup()
    def git(self,*args):return subprocess.run(['git','-C',str(self.root),*args],capture_output=True,check=True)
    def init(self):
        self.git('init','-q');self.git('config','user.name','Test');self.git('config','user.email','test@example.invalid')
        (self.root/'app.py').write_text('print(1)\n');self.git('add','app.py');self.git('commit','-qm','base')
    def enable(self):
        self.init();(self.root/'.git/info/exclude').write_text('/.leanweft/\n')
        with learning.connect(self.root,True):pass
    def payload(self,session='a',outcome=0):return {'hook_event_name':'PostToolUse','session_id':session,'tool_name':'Bash','tool_input':{'command':'PRIVATE_COMMAND_XYZ'},'tool_response':{'exit_code':outcome,'output':'PRIVATE_RESPONSE_XYZ'}}
    @unittest.skipUnless(shutil.which('git'),'Git unavailable')
    def test_opt_in_and_git_protection(self):
        self.init()
        with self.assertRaises(ValueError):learning.observe(self.root,self.payload())
        with self.assertRaises(ValueError):
            with learning.connect(self.root,True):pass
        self.assertFalse((self.root/'.leanweft').exists())
    @unittest.skipUnless(shutil.which('git'),'Git unavailable')
    def test_recurrence_privacy_and_unknown(self):
        self.enable()
        for sid,rc in [('a',1),('b',1),('c',0)]:learning.observe(self.root,self.payload(sid,rc))
        p=self.payload();p['tool_response']='unstructured output';learning.observe(self.root,p)
        r=learning.report(self.root);self.assertEqual(r['recurrence_candidates'][0]['calls'],4);self.assertEqual(r['recurrence_candidates'][0]['failures'],2)
        self.assertTrue(any(x['outcome']=='unknown' for x in r['events']))
        raw=(self.root/'.leanweft/learning.sqlite3').read_bytes();self.assertNotIn(b'PRIVATE_COMMAND_XYZ',raw);self.assertNotIn(b'PRIVATE_RESPONSE_XYZ',raw)
    @unittest.skipUnless(shutil.which('git'),'Git unavailable')
    def test_bounded_events_and_facts(self):
        self.enable()
        with patch.object(learning,'MAX_EVENTS',3),patch.object(learning,'MAX_FACTS',2):
            for _ in range(5):learning.observe(self.root,self.payload())
            self.assertEqual(sum(x['count'] for x in learning.report(self.root)['events']),3)
            learning.remember(self.root,'test','Use existing tests','verified');learning.remember(self.root,'test','Use focused tests','verified again');learning.remember(self.root,'build','Use native build','verified')
            self.assertEqual(learning.recall(self.root,['test'])[0]['instruction'],'Use focused tests')
            with self.assertRaises(ValueError):learning.remember(self.root,'extra','Another fact','verified')
            with self.assertRaises(ValueError):learning.remember(self.root,'test','password=private','verified')
            learning.usage(self.root,'skill','backend-test','unknown',None)
            self.assertIsNone(learning.report(self.root)['reported_usage'][0]['tokens'])
    @unittest.skipUnless(shutil.which('git'),'Git unavailable')
    def test_fragment_no_settings_mutation(self):
        self.enable();a=learning.fragment(self.root,'claude');b=learning.fragment(self.root,'codex')
        self.assertIn('PostToolUseFailure',a['hooks']);self.assertNotIn('PostToolUseFailure',b['hooks']);self.assertFalse((self.root/'.claude').exists())
    @unittest.skipUnless(shutil.which('git'),'Git unavailable')
    def test_task_growth_and_individual_regression(self):
        self.init();base=task_check.start(self.root);(self.root/'app.py').write_text('print(1)\nprint(2)\n');(self.root/'new.py').write_text('print(3)\n')
        meta={'version':'1','scope':'src','config_sha256':'a'*64,'revision':'base','complete':True,'exit_code':1}
        issue={'code':'S101','message':'private','filename':'app.py','location':{'row':1,'column':1}}
        result=task_check.finish(self.root,base,'ruff',[],[issue],meta,{**meta,'revision':'after'})
        self.assertTrue(result['clean_baseline']);self.assertTrue(result['review_growth']);self.assertTrue(result['review_regression']);self.assertEqual(result['regression']['new_or_changed'],1);self.assertFalse(result['quality_proven'])
    @unittest.skipUnless(shutil.which('git'),'Git unavailable')
    def test_dirty_baseline_not_task_attribution(self):
        self.init();(self.root/'app.py').write_text('print(2)\n');base=task_check.start(self.root);self.assertFalse(task_check.finish(self.root,base)['clean_baseline'])

class VercelIntegration(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();r=Path(self.tmp.name);self.source=r/'example';self.source.mkdir();self.project=r/'project';self.project.mkdir()
        self.skill=self.source/'SKILL.md';self.skill.write_text('---\nname: example\ndescription: Example\n---\nUse focused tests.\n')
        self.digest=skill_review.snapshot(self.source)[3];self.exe=Path(sys.executable)
    def tearDown(self):self.tmp.cleanup()
    def run_plan(self,apply=False,target='claude'):return skills_cli.prepare(self.source,self.project,target,self.digest,self.exe,'test-cli-1',apply)
    def test_preview_no_execution(self):
        with patch.object(skills_cli.subprocess,'run') as run:
            result=self.run_plan();run.assert_not_called()
        self.assertIn('--copy',result['command']);self.assertIn('--no-gitignore',result['command']);self.assertFalse(result['applied']);self.assertEqual(list(self.project.iterdir()),[])
    def test_changed_and_collision_refused(self):
        self.skill.write_text(self.skill.read_text()+'changed')
        with self.assertRaises(ValueError):self.run_plan()
        self.digest=skill_review.snapshot(self.source)[3];(self.project/'.agents/skills/example').mkdir(parents=True)
        with self.assertRaises(ValueError):self.run_plan()
    def fake_cli(self,target,mutate=False):
        def execute(cmd,**kwargs):
            if cmd[-1]=='--version':return subprocess.CompletedProcess(cmd,0,'test-cli-1\n','')
            dest=self.project/('.claude' if target=='claude' else '.agents')/'skills/example';dest.parent.mkdir(parents=True);shutil.copytree(self.source,dest)
            if mutate:(dest/'SKILL.md').write_text('changed')
            (self.project/'skills-lock.json').write_text('{"skills":{"example":{}}}')
            return subprocess.CompletedProcess(cmd,0)
        return execute
    def test_delegation_postverification_simulated(self):
        with patch.object(skills_cli.subprocess,'run',side_effect=self.fake_cli('claude')) as run:
            result=self.run_plan(True)
        self.assertEqual(run.call_count,2);self.assertTrue(result['verified_installed_bytes']);self.assertTrue(result['lockfile_present'])
    def test_mutated_install_refused_simulated(self):
        with patch.object(skills_cli.subprocess,'run',side_effect=self.fake_cli('codex',True)):
            with self.assertRaises(ValueError):self.run_plan(True,'codex')
    def test_cli_version_mismatch_refused(self):
        with patch.object(skills_cli.subprocess,'run',return_value=subprocess.CompletedProcess([],0,'wrong\n','')) as run:
            with self.assertRaises(ValueError):self.run_plan(True)
        self.assertEqual(run.call_count,1)
