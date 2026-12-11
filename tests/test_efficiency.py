"""Offline footprint and lean installation regressions, not token benchmarks."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
LEAN = {'solve'}
CORE = {'solve','discover','architect','plan','init','implement','test','review','security','deliver','learn','onboard'}

class EfficiencyTests(unittest.TestCase):
    def test_static_budget(self):
        limits = {'runtime/rules/eh-runtime.md': 1650,
                  'runtime/skills/eh-orchestrate/SKILL.md': 1850,
                  'runtime/skills/eh-solve/SKILL.md': 1450,
                  'BOOTSTRAP.md': 1500}
        for path, limit in limits.items():
            count = len((ROOT/path).read_text(encoding='utf-8').encode('utf-8'))
            self.assertLessEqual(count, limit, path)
        self.assertLessEqual(sum(len((ROOT/p).read_bytes()) for p in limits), 4851)
        headers = [(ROOT/f'runtime/skills/eh-{name}/SKILL.md').read_text(encoding='utf-8').split('---', 2)[1] for name in LEAN]
        self.assertLessEqual(sum(len(x.encode('utf-8')) for x in headers), 950)
        core_headers = [(ROOT/f'runtime/skills/eh-{name}/SKILL.md').read_text(encoding='utf-8').split('---', 2)[1] for name in CORE]
        self.assertLessEqual(sum(len(x.encode('utf-8')) for x in core_headers), 1400)

    def test_default_is_core_on_both_targets(self):
        for target, directory in [('claude', '.claude'), ('codex', '.agents')]:
            with self.subTest(target=target), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                subprocess.run([sys.executable, str(ROOT/'install.py'), '--project', tmp, '--target', target], check=True, capture_output=True, timeout=15)
                self.assertEqual({f.parent.name[3:] for f in (root/directory/'skills').glob('*/SKILL.md')}, CORE)
                self.assertFalse((root/'.claude/agents').exists())
                self.assertFalse((root/'.codex/agents').exists())
                self.assertFalse((root/'.leanweft').exists())
                self.assertFalse((root/'.gitignore').exists())
                self.assertFalse((root/'.claude/settings.json').exists())

    def test_prune_is_opt_in_with_reference(self):
        for target, directory in [('claude', '.claude'), ('codex', '.agents')]:
            with self.subTest(target=target), tempfile.TemporaryDirectory() as tmp:
                subprocess.run([sys.executable, str(ROOT/'install.py'), '--project', tmp, '--target', target, '--skills', 'prune'], check=True, capture_output=True, timeout=30)
                base = Path(tmp)/directory/'skills'
                self.assertEqual([f.parent.name for f in base.glob('*/SKILL.md')], ['eh-prune'])
                self.assertTrue((base/'eh-prune/references/entropy.md').is_file())
                if target == 'codex':
                    self.assertTrue((base/'eh-prune/agents/openai.yaml').is_file())
                else:
                    self.assertIn('disable-model-invocation: true', (base/'eh-prune/SKILL.md').read_text())
