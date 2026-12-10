import io
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
import output, regression, native_hook, decisions

META={'version':'1','scope':'src','config_sha256':'a'*64,'revision':'a','complete':True,'exit_code':1}
def ruff(rule,line,path='src/main.py'):return {'code':rule,'message':'private','filename':path,'location':{'row':line,'column':1}}

class ControlTests(unittest.TestCase):
    def test_compaction_bounds_raw(self):
        raw=b'first\n'+b'ordinary\n'*50+b'ERROR meaningful\n'+b'x'*20000+b'\nlast\n';d=output.summarize(io.BytesIO(raw),2)
        self.assertEqual(d['lines'],54);self.assertEqual(d['oversized_lines'],1);self.assertGreater(d['omitted_lines'],40);self.assertIn('ERROR meaningful',str(d));self.assertEqual(d['excerpts'][-1]['text'],'last')
    def test_command_status_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'log';cmd=[sys.executable,'-c','import sys;print("failed");sys.exit(7)'];s,rc=output.run(cmd,p,Path(d),10,2);self.assertEqual(rc,7);self.assertEqual(s['exit_code'],7);self.assertIn(b'failed',p.read_bytes())
            with self.assertRaises(FileExistsError):output.run(cmd,p,Path(d),10,2)
    def test_regression_net_hides_new(self):
        before=[ruff('F401',1),ruff('F401',2),ruff('F401',3)];after=[ruff('F401',1),ruff('S101',8)];r=regression.delta('ruff',before,after,META,META)
        self.assertEqual((r['new_or_changed'],r['fixed_or_changed'],r['existing']),(1,2,1));self.assertNotIn('src/main.py',json.dumps(r));self.assertNotIn('private',json.dumps(r))
    def test_severity_and_unknown(self):
        def e(sev,line=1):return [{'filePath':'/tmp/x/a.js','messages':[{'severity':sev,'ruleId':'rule','line':line,'column':1}]}]
        r=regression.delta('eslint',e(1),e(2),META,META,'/tmp/x','/tmp/x');self.assertEqual(r['severity_changed_identity_count'],1);self.assertEqual(r['new_by_severity'],{'error':1})
        self.assertEqual(regression.delta('eslint',e(1),e(2,None),META,META,'/tmp/x','/tmp/x')['unknown_after'],1)
    def test_history_and_incompatible(self):
        h=[ruff('X',1)];d=regression.delta('ruff',[],h,META,META,history=h,hp=META);self.assertEqual(d['returned_candidates'],1)
        with self.assertRaises(ValueError):regression.delta('ruff',[],h,META,{**META,'scope':'other'})
    def test_sarif_fingerprint(self):
        def report(line):return {'version':'2.1.0','runs':[{'tool':{'driver':{'name':'test','version':'1'}},'results':[{'ruleId':'A','level':'error','fingerprints':{'identity':'abc'},'locations':[{'physicalLocation':{'artifactLocation':{'uri':'src/a.cs'},'region':{'startLine':line}}}]}]}]}
        self.assertEqual(regression.delta('sarif',report(1),report(9),META,META)['existing'],1)
    def test_hook_no_grant(self):
        def e(tool,data):return native_hook.decide({'hook_event_name':'PreToolUse','tool_name':tool,'tool_input':data})
        self.assertEqual(e('Edit',{'file_path':'src/app.py'}),{});self.assertEqual(e('Bash',{'command':'echo ok'}),{})
        self.assertEqual(e('Write',{'file_path':'.claude/settings.json'})['hookSpecificOutput']['permissionDecision'],'deny');self.assertEqual(e('apply_patch',{'command':'*** Begin Patch\n*** Update File: AGENTS.md\n*** End Patch'})['hookSpecificOutput']['permissionDecision'],'deny')
        self.assertEqual(e('apply_patch',{'command':'*** Begin Patch\n*** Update File: app.py\n*** End Patch'}),{})
    def test_hook_recovery_only(self):
        self.assertEqual(native_hook.decide({'hook_event_name':'SessionStart','source':'startup'}),{});r=native_hook.decide({'hook_event_name':'SessionStart','source':'compact'});self.assertIn('STATE.md',json.dumps(r));self.assertNotIn('permissionDecision',json.dumps(r))
    def test_decisions_bounded(self):
        d={'kind':'tool','name':'ruff','version':'1','scope':'src','need':'quality','source':'local artifact','approval':'review-1','status':'pilot','sha256':'a'*64};self.assertFalse(decisions.validate([d])['authorization_proven'])
        with self.assertRaises(ValueError):decisions.validate([d,d])
        with self.assertRaises(ValueError):decisions.validate([{**d,'sha256':'unknown'}])
