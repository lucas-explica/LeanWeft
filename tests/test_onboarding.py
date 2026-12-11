"""Offline onboarding packaging and policy checks, not LLM compliance or learning-time benchmarks."""
from pathlib import Path
import unittest

from install import CORE, EXPLICIT, ROOT, runtime_entries


class OnboardingTests(unittest.TestCase):
    def test_router_profiles_bundle_one_reference_and_manual_skill_in_core(self):
        reference = (ROOT / 'runtime/skills/eh-solve/references/onboarding.md').read_bytes()
        for target, base in [('claude', '.claude'), ('codex', '.agents')]:
            skills = Path(base) / 'skills'
            for selection in (['lean'], ['core'], ['all'], ['core', 'onboard']):
                with self.subTest(target=target, selection=selection):
                    entries = runtime_entries(target, selection)
                    self.assertEqual(entries[skills / 'eh-solve/references/onboarding.md'], reference)
                    self.assertNotIn(skills / 'eh-onboard/references/onboarding.md', entries)
                    self.assertEqual(skills / 'eh-onboard/SKILL.md' in entries,
                                     selection != ['lean'])
                    if selection != ['lean']:
                        onboard = skills / 'eh-onboard/SKILL.md'
                        if target == 'claude':
                            self.assertIn(b'disable-model-invocation: true', entries[onboard])
                        else:
                            self.assertEqual(entries[onboard.parent/'agents/openai.yaml'], EXPLICIT)
                    self.assertIn(b'references/onboarding.md', entries[skills / 'eh-solve/SKILL.md'])
                    self.assertFalse(any(p.suffix in ('.py', '.sh', '.exe') for p in entries))
            self.assertIn('onboard', CORE)

    def test_explicit_manual_skill_has_reference_and_native_policy(self):
        reference = (ROOT / 'runtime/skills/eh-solve/references/onboarding.md').read_bytes()
        for target, base in [('claude', '.claude'), ('codex', '.agents')]:
            with self.subTest(target=target):
                skill = Path(base) / 'skills/eh-onboard'
                entries = runtime_entries(target, ['onboard'])
                self.assertEqual(entries[skill / 'references/onboarding.md'], reference)
                self.assertNotIn(skill.parent / 'eh-solve/SKILL.md', entries)
                if target == 'claude':
                    self.assertIn(b'disable-model-invocation: true', entries[skill / 'SKILL.md'])
                else:
                    self.assertEqual(entries[skill / 'agents/openai.yaml'], EXPLICIT)
                    self.assertNotIn(b'$ARGUMENTS', entries[skill / 'SKILL.md'])

    def test_copy_only_matches_canonical_policy(self):
        reference = (ROOT / 'runtime/skills/eh-solve/references/onboarding.md').read_text(encoding='utf-8')
        standalone = (ROOT / 'prompts/standalone/onboard.md').read_text(encoding='utf-8')
        self.assertEqual(standalone, reference + '\nFirst task or challenge (optional): [describe]\n')
        for phrase in ('5–10 minutes', 'maximum 900 words', 'read-only', 'do not solve the challenge',
                       'do not run them by default', 'never hide a risk'):
            self.assertIn(phrase, reference)
        bootstrap = (ROOT / 'BOOTSTRAP.md').read_text(encoding='utf-8')
        self.assertIn('Onboard: 5–10 min brief', bootstrap)
        self.assertIn('save only if authorized; no plan; stop', bootstrap)

    def test_router_retains_single_entry_and_onboarding_is_early(self):
        router = (ROOT / 'runtime/skills/eh-solve/SKILL.md').read_text(encoding='utf-8')
        self.assertLess(router.index('Onboarding only:'), router.index('New product/unclear feature:'))
        self.assertIn('brief or authorized Markdown; stop', router)
        self.assertIn('read references/security.md before design/edit', router)

    def test_document_delivery_policy_and_reuse(self):
        # Static instruction contract, not proof that a native agent follows it.
        reference = (ROOT / 'runtime/skills/eh-solve/references/onboarding.md').read_text(encoding='utf-8')
        for phrase in ('offer once to save it as Markdown', 'explicitly authorized Markdown guide',
                       '`quick`', '`save` or `refresh`', 'do not enter plan mode',
                       'never use a plan file', 'existing developer onboarding guide first',
                       'repository-wide recursive glob', 'harness ownership receipts',
                       '`docs/ONBOARDING.md`', 'root `ONBOARDING.md`',
                       'Never write outside the project', 'preserve existing useful sections',
                       'do not rewrite an already accurate guide', 'return the full brief in chat',
                       'not a second full brief', 'Do not commit, push'):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, reference)
        skill = (ROOT / 'runtime/skills/eh-onboard/SKILL.md').read_text(encoding='utf-8')
        self.assertIn('authorized Markdown guide', skill)
        self.assertIn('No plan mode', skill)
        quick = (ROOT / 'prompts/quick/onboard.md').read_text(encoding='utf-8')
        for phrase in ('quick means chat only', 'save/refresh authorizes only the guide',
                       'docs/ONBOARDING.md', 'Never use a plan file', 'No plan mode'):
            self.assertIn(phrase, quick)
