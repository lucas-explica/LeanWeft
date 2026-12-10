import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

INSTALL = Path(__file__).resolve().parents[1] / 'install.py'
PROFILE = '''# Project profile
## Stack and boundaries
- Node: package.json
## Conventions and contracts
- Existing routes
## Checks
- npm test: not run
## Risks and unknowns
- Database unknown
## Learning policy
- Writes: enabled
'''

class InstallerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='eh test ')
        self.project = Path(self.tmp.name) / 'project with spaces'
        self.project.mkdir()
        self.claude = self.project / '.claude'
        self.skill = self.claude / 'skills/eh-setup/SKILL.md'
        self.receipt = self.claude / 'eh/setup-receipt.json'
        self.profile = self.project / '.leanweft/PROJECT.md'
    def tearDown(self): self.tmp.cleanup()
    def run_cli(self, *args, ok=True):
        p = subprocess.run([sys.executable, str(INSTALL), '--project', str(self.project), *args], text=True, capture_output=True)
        self.assertEqual(p.returncode == 0, ok, p.stdout+p.stderr)
        return p
    def setup(self): self.run_cli('--setup','--agents','--skills','all')
    def make_profile(self, data=PROFILE):
        self.profile.parent.mkdir(parents=True, exist_ok=True)
        self.profile.write_text(data)
    def snapshot(self): return {str(p.relative_to(self.project)):p.read_bytes() for p in self.project.rglob('*') if p.is_file()}
    def test_dry_run(self):
        self.run_cli('--setup','--agents','--dry-run'); self.assertFalse(self.claude.exists())
    def test_install_repeat(self):
        self.setup(); old=self.snapshot(); self.setup(); self.assertEqual(self.snapshot(),old)
        self.assertEqual(len(list((self.claude/'agents').glob('*.md'))),5)
        self.assertEqual(len(list((self.claude/'skills').glob('*/SKILL.md'))),22)
        for name in ('discover','architect','init','orchestrate','adapt'):
            self.assertTrue((self.claude/'skills'/f'eh-{name}'/'SKILL.md').is_file())
    def test_greenfield_subset(self):
        self.run_cli('--skills','orchestrate','discover','architect','init','--setup')
        self.assertEqual(len(list((self.claude/'skills').glob('*/SKILL.md'))),5)
        self.assertFalse((self.project/'README.md').exists())
        self.assertFalse((self.project/'package.json').exists())
        self.assertFalse(self.profile.exists())
        self.make_profile('# Project profile\n## Stack and boundaries\n- Empty application workspace; no stack verified.\n## Conventions and contracts\n- No application contracts observed.\n## Checks\n- No application checks available; not run.\n## Risks and unknowns\n- Product and stack undecided.\n## Learning policy\n- Writes: disabled\n')
        self.run_cli('--finalize')
        self.assertFalse(self.skill.exists())
        self.assertTrue(self.profile.is_file())
        self.assertTrue((self.claude/'skills/eh-orchestrate/SKILL.md').is_file())
    def test_adapt_selective(self):
        self.run_cli('--skills','adapt')
        skill = self.claude/'skills/eh-adapt/SKILL.md'
        self.assertTrue(skill.is_file())
        self.assertIn('disable-model-invocation: true', skill.read_text())
        self.assertFalse((self.project/'.leanweft/HARNESS.md').exists())
        self.assertFalse((self.claude/'agents').exists())
        self.assertFalse((self.claude/'settings.json').exists())
    def test_local_extension_preserved(self):
        local = self.claude/'agents/eh-local-custom.md'
        local.parent.mkdir(parents=True)
        local.write_text('user-owned extension')
        self.run_cli('--skills','adapt','--agents')
        self.assertEqual(local.read_text(), 'user-owned extension')
    def test_selective(self):
        self.run_cli('--skills','solve','review','learn'); self.assertEqual(len(list((self.claude/'skills').glob('*/SKILL.md'))),3)
        self.assertFalse(self.skill.exists())
    def test_existing_rules_conflict_preflight(self):
        path=self.claude/'rules/eh-runtime.md'; path.parent.mkdir(parents=True); path.write_text('custom')
        before=self.snapshot(); self.run_cli('--setup','--agents',ok=False); self.assertEqual(before,self.snapshot())
    def test_unrelated_files_preserved(self):
        self.claude.mkdir(); user=self.claude/'settings.json'; user.write_text('{"custom":true}'); (self.project/'CLAUDE.md').write_text('existing')
        self.setup(); self.make_profile(); self.run_cli('--finalize'); self.assertEqual(user.read_text(),'{"custom":true}'); self.assertEqual((self.project/'CLAUDE.md').read_text(),'existing')
    def test_finalize_requires_profile(self):
        self.setup(); self.run_cli('--finalize',ok=False); self.assertTrue(self.skill.exists()); self.assertTrue(self.receipt.exists())
    def test_finalize_rejects_incomplete_profile(self):
        self.setup(); self.make_profile('# placeholder'); self.run_cli('--finalize',ok=False); self.assertTrue(self.skill.exists())
    def test_finalize_rejects_ambiguous_policy(self):
        self.setup(); self.make_profile(PROFILE+'- Writes: disabled\n'); self.run_cli('--finalize',ok=False); self.assertTrue(self.skill.exists())
    def test_finalize_modified_setup(self):
        self.setup(); self.make_profile(); self.skill.write_text('custom'); self.run_cli('--finalize',ok=False); self.assertEqual(self.skill.read_text(),'custom')
    def test_finalize_dry_and_repeat(self):
        self.setup(); self.make_profile(); before=self.snapshot(); self.run_cli('--finalize','--dry-run'); self.assertEqual(before,self.snapshot()); self.run_cli('--finalize'); self.assertFalse(self.skill.exists()); self.assertFalse(self.receipt.exists()); self.assertEqual(self.profile.read_text(),PROFILE); self.run_cli('--finalize'); self.setup(); self.assertFalse(self.skill.exists())
    def test_recover_interrupted_setup(self):
        self.setup(); self.skill.unlink(); self.setup(); self.assertTrue(self.skill.exists())
    def test_recover_interrupted_finalize(self):
        self.setup(); self.make_profile(); self.skill.unlink(); self.run_cli('--finalize'); self.assertFalse(self.receipt.exists()); self.assertEqual(self.profile.read_text(),PROFILE)
    def test_foreign_setup(self):
        self.skill.parent.mkdir(parents=True); self.skill.write_text('custom'); before=self.snapshot(); self.run_cli('--setup',ok=False); self.assertEqual(before,self.snapshot())
    @unittest.skipIf(os.name=='nt','symlink permissions vary on Windows')
    def test_symlink(self):
        outside=Path(self.tmp.name)/'outside'; outside.mkdir(); self.claude.symlink_to(outside,target_is_directory=True); self.run_cli('--setup',ok=False); self.assertEqual(list(outside.iterdir()),[])
    def test_unknown_skill(self):
        self.run_cli('--skills','nonexistent',ok=False); self.assertFalse(self.claude.exists())

if __name__=='__main__': unittest.main()
