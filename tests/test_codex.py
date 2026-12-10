from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import tomllib

INSTALL = Path(__file__).resolve().parents[1]/'install.py'
PROFILE = '''# Project profile
## Stack and boundaries
- No application files observed.
## Conventions and contracts
- None yet.
## Checks
- Not run; no application checks.
## Risks and unknowns
- Product undecided.
## Learning policy
- Writes: disabled
'''

class CodexTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.root=Path(self.tmp.name)/'project with spaces'; self.root.mkdir()
    def tearDown(self): self.tmp.cleanup()
    def run_cli(self,*args,ok=True,target='codex'):
        result=subprocess.run([sys.executable,str(INSTALL),'--project',str(self.root),'--target',target,*args],capture_output=True,text=True)
        self.assertEqual(result.returncode==0,ok,result.stdout+result.stderr)
        return result
    def snapshot(self): return {str(p.relative_to(self.root)):p.read_bytes() for p in self.root.rglob('*') if p.is_file()}
    def profile(self):
        p=self.root/'.leanweft/PROJECT.md';p.parent.mkdir();p.write_text(PROFILE)
    def test_native_layout_and_idempotence(self):
        self.run_cli('--agents','--skills','all'); before=self.snapshot();self.run_cli('--agents','--skills','all');self.assertEqual(before,self.snapshot())
        skills=list((self.root/'.agents/skills').glob('*/SKILL.md'));self.assertEqual(len(skills),20)
        self.assertTrue((self.root/'AGENTS.md').exists());self.assertFalse((self.root/'.claude').exists())
        for f in skills:
            text=f.read_text();self.assertNotIn('$ARGUMENTS',text);self.assertNotIn('disable-model-invocation:',text.split('---',2)[1])
            self.assertEqual((f.parent/'agents/openai.yaml').exists(),f.parent.name!='eh-solve')
        agents=list((self.root/'.codex/agents').glob('*.toml'));self.assertEqual(len(agents),5)
        for f in agents:
            a=tomllib.loads(f.read_text());self.assertEqual(set(a),{'name','description','developer_instructions'});self.assertIn('No edits',a['developer_instructions'])
    def test_existing_agents_md_refused(self):
        (self.root/'AGENTS.md').write_text('User policy');before=self.snapshot();self.run_cli('--agents',ok=False);self.assertEqual(before,self.snapshot())
    def test_setup_finalize_shared_memory(self):
        self.run_cli('--setup','--skills','solve');self.profile();self.run_cli('--finalize');self.assertTrue((self.root/'.leanweft/PROJECT.md').exists());self.assertFalse((self.root/'.agents/skills/eh-setup/SKILL.md').exists());self.assertTrue((self.root/'.agents/skills/eh-solve/SKILL.md').exists())
        self.run_cli('--setup','--skills','solve',target='claude');self.assertFalse((self.root/'.claude/skills/eh-setup/SKILL.md').exists())
    def test_modified_setup_policy_blocks_all_removals(self):
        self.run_cli('--setup','--skills','solve');self.profile();f=self.root/'.agents/skills/eh-setup/agents/openai.yaml';f.write_text('custom');before=self.snapshot();self.run_cli('--finalize',ok=False);self.assertEqual(before,self.snapshot())
    def test_dry_run(self):
        self.run_cli('--agents','--setup','--dry-run');self.assertEqual(self.snapshot(),{})
    def test_conflict_in_agent_preflight(self):
        p=self.root/'.codex/agents/eh-reviewer.toml';p.parent.mkdir(parents=True);p.write_text('custom');before=self.snapshot();self.run_cli('--agents',ok=False);self.assertEqual(before,self.snapshot())
    def test_dual_target(self):
        self.run_cli('--agents','--skills','solve'); self.run_cli('--agents','--skills','solve',target='claude');self.assertTrue((self.root/'.claude/skills/eh-solve/SKILL.md').exists());self.assertTrue((self.root/'.agents/skills/eh-solve/SKILL.md').exists())
