"""Offline adapter/packaging checks; real-agent behavior requires client evaluation."""
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'tools'))
from install import CORE, runtime_entries, check_shared_owner
import manage


class NativeCapabilitiesTests(unittest.TestCase):
    def test_router_only_has_full_portable_stages(self):
        for target, base in [('claude', '.claude'), ('codex', '.agents'), ('antigravity', '.agents')]:
            with self.subTest(target=target):
                entries = runtime_entries(target, ['lean'])
                router = Path(base)/'skills/eh-solve'
                self.assertEqual({p for p in entries if p.name == 'SKILL.md'}, {router/'SKILL.md'})
                for name in (set(CORE) | {'prune'}) - {'solve'}:
                    self.assertEqual(entries[router/'references'/f'stage-{name}.md'],
                                     (ROOT/'runtime/skills'/f'eh-{name}'/'SKILL.md').read_bytes())
                for name in ('native-capabilities.md', 'security.md', 'greenfield.md', 'onboarding.md'):
                    self.assertEqual(entries[router/'references'/name],
                                     (ROOT/'runtime/skills/eh-solve/references'/name).read_bytes())
                self.assertIn(router/'references/entropy.md', entries)
                self.assertFalse(any(p.name == 'openai.yaml' for p in entries))

    def test_core_does_not_duplicate_installed_stages(self):
        for target, base in [('claude', '.claude'), ('codex', '.agents')]:
            entries = runtime_entries(target, ['core'])
            router = Path(base)/'skills/eh-solve/references'
            for name in set(CORE) - {'solve'}:
                self.assertNotIn(router/f'stage-{name}.md', entries)
            self.assertIn(router/'stage-prune.md', entries)
            with_prune = runtime_entries(target, ['core', 'prune'])
            self.assertNotIn(router/'stage-prune.md', with_prune)
            self.assertNotIn(router/'entropy.md', with_prune)

    def test_standalone_stage_has_capability_contract(self):
        for target, base in [('claude', '.claude'), ('codex', '.agents')]:
            for name in ('prune', 'review', 'security'):
                entries = runtime_entries(target, [name])
                path = Path(base)/'skills'/f'eh-{name}'/'references/native-capabilities.md'
                self.assertEqual(entries[path], (ROOT/'runtime/skills/eh-solve/references/native-capabilities.md').read_bytes())

    def test_antigravity_uses_only_portable_metadata(self):
        entries = runtime_entries('antigravity', ['lean'])
        skill = entries[Path('.agents/skills/eh-solve/SKILL.md')].decode()
        self.assertNotIn('disable-model-invocation:', skill)
        self.assertNotIn('$ARGUMENTS', skill)
        self.assertEqual(entries[Path('AGENTS.md')], (ROOT/'runtime/rules/eh-runtime.md').read_bytes())
        self.assertFalse(any('.codex' in p.parts or '.claude' in p.parts for p in entries))
        with self.assertRaises(ValueError):
            runtime_entries('antigravity', ['core'])
        with self.assertRaises(ValueError):
            runtime_entries('antigravity', ['lean'], agents=True)
        self.assertFalse(manage.managed_path('.codex/agents/eh-test.toml', 'antigravity'))
        self.assertFalse(manage.managed_path('.agents/skills/eh-other/SKILL.md', 'antigravity'))

    def test_managed_shared_layout_cannot_have_two_owners(self):
        for owner, other in [('codex', 'antigravity'), ('antigravity', 'codex')]:
            with self.subTest(owner=owner), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                manage.operate(root, owner, 'install', selection=['lean'], apply=True)
                before = {p: p.read_bytes() for p in root.rglob('*') if p.is_file()}
                with self.assertRaises(ValueError):
                    manage.operate(root, other, 'install', selection=['lean'], apply=True)
                with self.assertRaises(ValueError):
                    check_shared_owner(root, other)
                self.assertEqual(before, {p: p.read_bytes() for p in root.rglob('*') if p.is_file()})
                self.assertEqual(set(manage.operate(root, owner, 'doctor')['files'].values()), {'ok'})
                manage.operate(root, owner, 'uninstall', apply=True)
                manage.operate(root, other, 'install', selection=['lean'], apply=True)
                self.assertEqual(set(manage.operate(root, other, 'doctor')['files'].values()), {'ok'})

    def test_pending_shared_journal_blocks_other_owner(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            journal = root/'.leanweft/transaction-codex.json'
            journal.parent.mkdir()
            journal.write_text('{}', encoding='utf-8')
            with self.assertRaises(ValueError):
                manage.operate(root, 'antigravity', 'install', selection=['lean'], apply=True)
            self.assertFalse((root/'AGENTS.md').exists())

    def test_contract_preserves_scope_and_evidence(self):
        ref = (ROOT/'runtime/skills/eh-solve/references/native-capabilities.md').read_text(encoding='utf-8')
        for guard in ('One writer', 'No parallel writers', 'fill only', 'missing critical evidence',
                      'read-only', 'not correctness review', 'not necessarily invocable'):
            self.assertIn(guard.lower(), ref.lower())
        bootstrap = (ROOT/'BOOTSTRAP.md').read_text(encoding='utf-8')
        self.assertIn('Native only for verified gaps', bootstrap)
        deliver = (ROOT/'runtime/skills/eh-deliver/SKILL.md').read_text(encoding='utf-8')
        self.assertIn('block acceptance for missing critical evidence', deliver)


if __name__ == '__main__':
    unittest.main()
