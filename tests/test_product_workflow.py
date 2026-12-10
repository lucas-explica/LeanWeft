"""Offline packaging and provenance regressions; not model compliance tests."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'tools'))
import manage
from install import runtime_entries


class ProductWorkflowTests(unittest.TestCase):
    def test_lean_has_canonical_procedure_both_targets(self):
        canonical = (ROOT/'runtime/skills/eh-solve/references/greenfield.md').read_bytes()
        for target, base in [('claude', '.claude'), ('codex', '.agents')]:
            with self.subTest(target=target):
                entries = runtime_entries(target, ['lean'])
                skill = Path(base)/'skills/eh-solve'
                self.assertEqual(entries[skill/'references/greenfield.md'], canonical)
                self.assertIn(b'references/greenfield.md before stack/plan', entries[skill/'SKILL.md'])
                self.assertEqual([p for p in entries if p.name == 'SKILL.md'], [skill/'SKILL.md'])
                self.assertFalse(any(p.name.endswith('.py') for p in entries))

    def test_optional_stages_share_procedure_and_work_alone(self):
        for target, base in [('claude', '.claude'), ('codex', '.agents')]:
            for stage in ('discover', 'architect', 'init'):
                with self.subTest(target=target, stage=stage):
                    root = Path(base)/'skills'
                    standalone = runtime_entries(target, [stage])
                    mixed = runtime_entries(target, ['solve', stage])
                    name = root/('eh-'+stage)/'references/greenfield.md'
                    self.assertEqual(standalone[name], mixed[root/'eh-solve/references/greenfield.md'])
                    self.assertNotIn(name, mixed)
                    self.assertIn(b'../eh-solve/references/greenfield.md', mixed[root/('eh-'+stage)/'SKILL.md'])

    def test_selection_change_and_rollback_preserve_reference(self):
        for target, base in [('claude', '.claude'), ('codex', '.agents')]:
            with self.subTest(target=target), tempfile.TemporaryDirectory() as tmp:
                root=Path(tmp)
                manage.operate(root,target,'install',selection=['discover'],apply=True)
                own=root/base/'skills/eh-discover/references/greenfield.md'
                shared=root/base/'skills/eh-solve/references/greenfield.md'
                original=own.read_bytes()
                manage.operate(root,target,'upgrade',selection=['discover','solve'],apply=True)
                self.assertFalse(own.exists()); self.assertEqual(shared.read_bytes(),original)
                manage.operate(root,target,'rollback',apply=True)
                self.assertEqual(own.read_bytes(),original); self.assertFalse(shared.exists())

    def test_receipt_legacy_compatible_and_no_local_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            manage.operate(root,'claude','install',apply=True)
            path=root/manage.manifest_path('claude'); doc=json.loads(path.read_text())
            self.assertEqual(set(doc['source']),{'upstream','revision'})
            self.assertNotIn(str(root),json.dumps(doc['source']))
            del doc['source']; path.write_text(json.dumps(doc))
            self.assertNotIn('source',manage.operate(root,'claude','status'))
            preview=manage.operate(root,'claude','upgrade')
            self.assertEqual(preview['changes'],{manage.manifest_path('claude'):'replace'})
            manage.operate(root,'claude','upgrade',apply=True)
            self.assertIn('source',manage.operate(root,'claude','status'))
            manage.operate(root,'claude','rollback',apply=True)
            self.assertNotIn('source',manage.operate(root,'claude','status'))

    @unittest.skipUnless(shutil.which('git'),'Git unavailable')
    def test_source_revision_only_for_observable_clean_official_checkout(self):
        with tempfile.TemporaryDirectory() as tmp:
            src=Path(tmp)
            def git(*args):
                return subprocess.run(['git','-C',tmp,*args],capture_output=True,check=True).stdout.decode().strip()
            self.assertIsNone(manage.source_info(src)['revision'])
            git('init','-q'); git('config','user.name','Test'); git('config','user.email','test@example.invalid')
            git('remote','add','origin',manage.UPSTREAM+'.git')
            (src/'VERSION').write_text('1'); (src/'runtime').mkdir(); (src/'runtime/a.md').write_text('rule')
            git('add','.');git('commit','-qm','fixture'); head=git('rev-parse','HEAD')
            self.assertEqual(manage.source_info(src)['revision'],head)
            (src/'runtime/a.md').write_text('changed');self.assertIsNone(manage.source_info(src)['revision'])
            git('checkout','--','runtime/a.md');(src/'runtime/b.md').write_text('extra');self.assertIsNone(manage.source_info(src)['revision'])
            (src/'runtime/b.md').unlink(); (src/'.gitignore').write_text('runtime/ignored.md\n'); (src/'runtime/ignored.md').write_text('ignored extra')
            self.assertIsNone(manage.source_info(src)['revision'])
            (src/'runtime/ignored.md').unlink();git('remote','set-url','origin','https://example.invalid/other.git')
            self.assertIsNone(manage.source_info(src)['revision'])

    def test_invalid_source_metadata_rejected(self):
        doc,_=manage.bundle('claude',['lean'],False)
        doc['source']['revision']='not a revision'
        with self.assertRaises(ValueError): manage.validate_manifest(doc,'claude')
