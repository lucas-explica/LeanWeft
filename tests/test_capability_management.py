"""Offline packaging and ownership checks, not a claim of native-agent compliance."""
from pathlib import Path
import re
import shutil
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import manage
from install import CORE, runtime_entries


class CapabilityManagementTests(unittest.TestCase):
    def test_default_profiles_bundle_resolvers_without_native_skills(self):
        for target, base, profile in (
            ('claude', '.claude', 'core'), ('claude', '.claude', 'lean'),
            ('codex', '.agents', 'core'), ('codex', '.agents', 'lean'),
            ('antigravity', '.agents', 'lean'),
        ):
            with self.subTest(target=target, profile=profile):
                entries = runtime_entries(target, [profile])
                router = Path(base) / 'skills/eh-solve/references'
                native = {p.parent.name[3:] for p in entries if p.name == 'SKILL.md'}
                self.assertEqual(native, set(CORE) if profile == 'core' else {'solve'})
                self.assertIn(router / 'capability-management.md', entries)
                for name, refs in (('skills', ('providers.md', 'evaluation.md', 'security.md')),
                                   ('tools', ('catalog.json', 'review.md'))):
                    src = ROOT / 'runtime/skills' / ('eh-' + name)
                    stage = entries[router / ('stage-' + name + '.md')].decode()
                    self.assertEqual(stage, (src / 'SKILL.md').read_text(encoding='utf-8').replace('](references/', '](' + name + '-'))
                    for filename in refs:
                        dest = router / (name + '-' + filename)
                        self.assertEqual(entries[dest], (src / 'references' / filename).read_bytes())
                        self.assertTrue(manage.managed_path(dest.as_posix(), target))
                    for href in re.findall(r'\]\(([^)]+)\)', stage):
                        if '://' not in href:
                            self.assertIn(router / href, entries)
                self.assertFalse(any(p.suffix in ('.py', '.sh', '.exe') for p in entries))

    def test_native_resolver_is_not_duplicated(self):
        for target, base in [('claude', '.claude'), ('codex', '.agents')]:
            for profile in (['core', 'skills', 'tools'], ['all']):
                entries = runtime_entries(target, profile)
                router = Path(base) / 'skills/eh-solve/references'
                for name in ('skills', 'tools'):
                    self.assertNotIn(router / ('stage-' + name + '.md'), entries)
                    self.assertFalse(any(p.parent == router and p.name.startswith(name + '-') for p in entries))
                    self.assertIn(Path(base) / 'skills' / ('eh-' + name) / 'SKILL.md', entries)

    def test_historical_source_without_marker_remains_unbundled(self):
        with tempfile.TemporaryDirectory() as tmp:
            old = Path(tmp) / 'old'
            shutil.copytree(ROOT / 'runtime', old / 'runtime')
            shutil.copyfile(ROOT / 'install.py', old / 'install.py')
            shutil.copyfile(ROOT / 'VERSION', old / 'VERSION')
            (old / 'runtime/skills/eh-solve/references/capability-management.md').unlink()
            entries = runtime_entries('claude', ['core'], source=old)
            self.assertFalse(any(p.name in ('stage-skills.md', 'stage-tools.md', 'tools-catalog.json') for p in entries))
            project = Path(tmp) / 'project'; project.mkdir()
            for path, data in entries.items():
                dest = project / path; dest.parent.mkdir(parents=True, exist_ok=True); dest.write_bytes(data)
            manage.operate(project, 'claude', 'adopt', selection=['core'], previous=old, apply=True)
            external = project / '.claude/skills/existing/SKILL.md'
            external.parent.mkdir(parents=True); external.write_text('user-owned')
            preview = manage.operate(project, 'claude', 'upgrade')
            self.assertTrue(preview['changes'])
            self.assertFalse((project / '.claude/skills/eh-solve/references/stage-tools.md').exists())
            manage.operate(project, 'claude', 'upgrade', apply=True)
            self.assertTrue((project / '.claude/skills/eh-solve/references/stage-tools.md').is_file())
            self.assertEqual(set(manage.operate(project, 'claude', 'doctor')['files'].values()), {'ok'})
            manage.operate(project, 'claude', 'rollback', apply=True)
            self.assertFalse((project / '.claude/skills/eh-solve/references/stage-tools.md').exists())
            self.assertEqual(external.read_text(), 'user-owned')

    def test_explicit_capability_routing_and_reuse_contract(self):
        ref = ROOT / 'runtime/skills/eh-solve/references'
        contract = (ref / 'capability-management.md').read_text(encoding='utf-8')
        for text in ('Existing capabilities first', 'no whole-home scans', 'A config file is a hint',
                     'do not repeat reviews', 'never ask the user to construct a command',
                     'A prior decision is not new permission', 'missing critical evidence blocks delivery'):
            self.assertIn(text, contract)
        self.assertIn('capability-management.md', (ref / 'capabilities.md').read_text(encoding='utf-8'))
        self.assertIn('or capability requests', (ref.parent / 'SKILL.md').read_text(encoding='utf-8'))
