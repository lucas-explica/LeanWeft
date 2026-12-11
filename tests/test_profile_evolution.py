"""Managed profile evolution, legacy migration and ownership regressions."""
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'tools'))
import manage
import install


class ProfileEvolutionTests(unittest.TestCase):
    def test_recorded_core_follows_evolution_and_preserves_extras(self):
        old_core = tuple(n for n in install.CORE if n != 'onboard')
        for target, base in [('claude','.claude'), ('codex','.agents')]:
            with self.subTest(target=target), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                path = root/manage.manifest_path(target)
                skill = root/base/'skills/eh-onboard/SKILL.md'
                with patch.object(install, 'CORE', old_core):
                    manage.operate(root,target,'install',selection=['core','prune'],apply=True)
                old = path.read_bytes()
                self.assertEqual(json.loads(old)['selection'], ['core','prune'])
                self.assertFalse(skill.exists())
                mem = root/'.leanweft/PROJECT.md'; mem.write_text('user-owned')
                preview = manage.operate(root,target,'upgrade')
                self.assertEqual(preview['added_skills'], ['onboard'])
                self.assertEqual(preview['removed_skills'], [])
                self.assertEqual(path.read_bytes(),old); self.assertFalse(skill.exists())
                manage.operate(root,target,'upgrade',apply=True)
                self.assertTrue(skill.is_file())
                self.assertIn('prune',manage.operate(root,target,'status')['skills'])
                self.assertEqual(manage.operate(root,target,'upgrade')['changes'],{})
                manage.operate(root,target,'rollback',apply=True)
                self.assertEqual(path.read_bytes(),old); self.assertFalse(skill.exists())
                self.assertEqual(mem.read_text(),'user-owned')

    def test_legacy_receipt_is_not_guessed_and_can_migrate(self):
        old_core = sorted(set(install.CORE)-{'onboard'} | {'prune'})
        for target, base in [('claude','.claude'), ('codex','.agents')]:
            with self.subTest(target=target), tempfile.TemporaryDirectory() as tmp:
                root=Path(tmp); path=root/manage.manifest_path(target)
                manage.operate(root,target,'install',selection=old_core,apply=True)
                doc=json.loads(path.read_text()); del doc['selection']; path.write_bytes(manage.serialize(doc))
                old=path.read_bytes(); skill=root/base/'skills/eh-onboard/SKILL.md'
                status=manage.operate(root,target,'doctor')
                self.assertIsNone(status['selection'])
                self.assertEqual(status['suggested_core_selection'],['core','prune'])
                self.assertEqual(status['missing_core_skills'],['onboard'])
                result=manage.operate(root,target,'upgrade',apply=True)
                self.assertEqual(result['changes'],{}); self.assertEqual(path.read_bytes(),old)
                self.assertFalse(skill.exists())
                preview=manage.operate(root,target,'upgrade',selection=status['suggested_core_selection'])
                self.assertEqual(preview['added_skills'],['onboard']); self.assertEqual(preview['removed_skills'],[])
                self.assertEqual(path.read_bytes(),old)
                manage.operate(root,target,'upgrade',selection=status['suggested_core_selection'],apply=True)
                self.assertTrue(skill.exists()); self.assertEqual(json.loads(path.read_text())['selection'],['core','prune'])
                manage.operate(root,target,'rollback',apply=True)
                self.assertNotIn('selection',json.loads(path.read_text())); self.assertFalse(skill.exists())

    def test_exact_and_lean_selections_do_not_gain_onboard(self):
        for selected in (['lean'],sorted(set(install.CORE)-{'onboard'})):
            for target in ('claude','codex'):
                with self.subTest(target=target,selection=selected), tempfile.TemporaryDirectory() as tmp:
                    root=Path(tmp)
                    manage.operate(root,target,'install',selection=selected,apply=True)
                    result=manage.operate(root,target,'upgrade',apply=True)
                    self.assertEqual(result['changes'],{})
                    self.assertNotIn('onboard',result['skills'])
                    self.assertEqual(result['selection'],selected)
                    self.assertNotIn('suggested_core_selection',result)

    def test_legacy_migration_refuses_unowned_skill_conflict(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); manage.operate(root,'claude','install',selection=['lean'],apply=True)
            path=root/manage.manifest_path('claude'); doc=json.loads(path.read_text()); del doc['selection']; path.write_bytes(manage.serialize(doc))
            skill=root/'.claude/skills/eh-onboard/SKILL.md'; skill.parent.mkdir(); skill.write_text('custom')
            old=path.read_bytes()
            for apply in (False,True):
                with self.assertRaisesRegex(ValueError,'Unowned conflict'):
                    manage.operate(root,'claude','upgrade',selection=['core'],apply=apply)
            self.assertEqual(path.read_bytes(),old); self.assertEqual(skill.read_text(),'custom')

    def test_historical_core_adoption_uses_source_constant_without_execution(self):
        with tempfile.TemporaryDirectory() as tmp:
            old=Path(tmp)/'old'; old.mkdir(); root=Path(tmp)/'project'; root.mkdir()
            shutil.copytree(ROOT/'runtime',old/'runtime')
            (old/'VERSION').write_text('3.4.0')
            previous_core=tuple(n for n in install.CORE if n!='onboard')
            (old/'install.py').write_text('CORE = '+repr(previous_core)+'\nraise RuntimeError("must not execute")\n',encoding='utf-8')
            manifest,entries=manage.bundle('claude',['core'],False,old)
            self.assertNotIn('onboard',manifest['skills'])
            for k,v in entries.items():
                path=root/k; path.parent.mkdir(parents=True,exist_ok=True); path.write_bytes(v)
            manage.operate(root,'claude','adopt',selection=['core'],previous=old,apply=True)
            status=manage.operate(root,'claude','status')
            self.assertIsNone(status['selection']); self.assertEqual(status['missing_core_skills'],['onboard'])

    def test_invalid_profile_receipt_rejected(self):
        doc,_=manage.bundle('claude',['lean'],False)
        for bad in ([], ['lean','core'], ['lean','prune'], ['onboard'], ['solve','solve'], 'core'):
            with self.subTest(selection=bad):
                with self.assertRaises(ValueError): manage.validate_manifest(dict(doc,selection=bad),'claude')
