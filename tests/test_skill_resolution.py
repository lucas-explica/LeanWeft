from pathlib import Path
import json
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
HELPER = ROOT/'tools/skill_review.py'

class SkillResolutionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.source = self.root/'example-skill'; self.source.mkdir()
        self.project = self.root/'project'; self.project.mkdir()
        self.skill = self.source/'SKILL.md'
        self.skill.write_text('---\nname: example-skill\ndescription: Example skill for testing\n---\n\nUse focused checks.\n',encoding='utf-8')
        (self.source/'references').mkdir()
        (self.source/'references/notes.md').write_text('Reference',encoding='utf-8')
    def tearDown(self): self.tmp.cleanup()
    def cli(self,*args,ok=True):
        p = subprocess.run([sys.executable,str(HELPER),*map(str,args)],capture_output=True,text=True,timeout=15)
        self.assertEqual(p.returncode==0,ok,p.stdout+p.stderr)
        return json.loads(p.stdout) if ok else p.stderr
    def review(self): return self.cli('review',self.source)
    def install(self,digest,target='claude',ok=True):
        return self.cli('install',self.source,'--project',self.project,'--target',target,'--sha256',digest,ok=ok)
    def test_review_deterministic_and_read_only(self):
        a=self.review(); self.assertEqual(a,self.review()); self.assertEqual(len(a['files']),2); self.assertFalse(list(self.project.iterdir()))
    def test_changed_snapshot_refused(self):
        digest=self.review()['sha256']; self.skill.write_text(self.skill.read_text()+'Changed')
        self.install(digest,ok=False); self.assertFalse(list(self.project.iterdir()))
    def test_claude_install_and_no_overwrite(self):
        digest=self.review()['sha256']; result=self.install(digest); dest=Path(result['destination'])
        self.assertIn('disable-model-invocation: true',(dest/'SKILL.md').read_text())
        self.assertEqual((dest/'references/notes.md').read_bytes(),(self.source/'references/notes.md').read_bytes())
        self.install(digest,ok=False); self.install(digest,'codex',ok=False)
        self.assertFalse((self.project/'.claude/settings.json').exists())
    def test_codex_manual_install(self):
        result=self.install(self.review()['sha256'],'codex'); dest=Path(result['destination'])
        self.assertEqual((dest/'SKILL.md').read_bytes(),self.skill.read_bytes())
        self.assertIn('allow_implicit_invocation: false',(dest/'agents/openai.yaml').read_text())
        self.assertFalse((self.project/'AGENTS.md').exists())
    def test_executable_payload_refused(self):
        (self.source/'script.py').write_text('print(1)'); self.cli('review',self.source,ok=False)
    def test_hidden_file_refused(self):
        (self.source/'.hidden.md').write_text('Hidden'); self.cli('review',self.source,ok=False)
    def test_privileged_metadata_refused(self):
        self.skill.write_text(self.skill.read_text().replace('description:', 'allowed-tools: Bash\ndescription:'))
        self.cli('review',self.source,ok=False)
    def test_budget_refused(self):
        (self.source/'large.md').write_bytes(b'x'*140000); self.cli('review',self.source,ok=False)
    def test_symlink_refused(self):
        try: (self.source/'link.md').symlink_to(self.skill)
        except OSError: self.skipTest('symlink unavailable')
        self.cli('review',self.source,ok=False)
    def test_resolver_is_opt_in_and_references_installed(self):
        for target,base in [('claude','.claude'),('codex','.agents')]:
            with self.subTest(target=target), tempfile.TemporaryDirectory() as tmp:
                p=Path(tmp)
                subprocess.run([sys.executable,str(ROOT/'install.py'),'--project',tmp,'--target',target],check=True,capture_output=True,timeout=15)
                dest=p/base/'skills/eh-skills'; self.assertFalse(dest.exists())
                subprocess.run([sys.executable,str(ROOT/'install.py'),'--project',tmp,'--target',target,'--skills','skills'],check=True,capture_output=True,timeout=15)
                self.assertEqual({x.name for x in (dest/'references').glob('*.md')},{'evaluation.md','providers.md','security.md'})
                self.assertTrue((dest/'SKILL.md').exists())
