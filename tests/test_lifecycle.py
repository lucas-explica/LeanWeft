from pathlib import Path
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
import manage

class LifecycleTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.root=Path(self.tmp.name)/'project';self.root.mkdir()
    def tearDown(self):self.tmp.cleanup()
    def op(self,action,target='claude',**kwargs):return manage.operate(self.root,target,action,**kwargs)
    def test_preview_install_status_both(self):
        for target in ('claude','codex'):
            self.assertTrue(self.op('install',target)['changes']);self.assertFalse((self.root/'.leanweft').exists() if target=='claude' else (self.root/'AGENTS.md').exists())
            self.op('install',target,apply=True);r=self.op('status',target);self.assertEqual(r['version'],'3.4.0');self.assertEqual(set(r['files'].values()),{'ok'})
            base='.claude' if target=='claude' else '.agents';self.assertTrue((self.root/base/'skills/eh-solve/references/capabilities.md').exists())
    def test_conflict_and_customization(self):
        rule=self.root/'AGENTS.md';rule.write_text('custom')
        with self.assertRaises(ValueError):self.op('install','codex',apply=True)
        self.assertEqual(rule.read_text(),'custom');self.assertFalse((self.root/'.leanweft').exists())
        self.op('install',apply=True);r=self.root/'.claude/rules/eh-runtime.md';r.write_text('edited')
        self.assertIn('modified',self.op('status')['files'].values())
        for action in ('upgrade','uninstall'):
            with self.assertRaises(ValueError):self.op(action,apply=True)
        self.assertEqual(r.read_text(),'edited')
    def test_upgrade_rollback_uninstall_preserve(self):
        self.op('install',apply=True);mem=self.root/'.leanweft/PROJECT.md';mem.write_text('mine');external=self.root/'.claude/skills/other/SKILL.md';external.parent.mkdir();external.write_text('mine')
        sel=['orchestrate','solve','discover','architect','init','learn','prune'];preview=self.op('diff',selection=sel);self.assertTrue(preview['diffs']);self.assertFalse((self.root/'.claude/skills/eh-prune/SKILL.md').exists())
        self.op('upgrade',selection=sel,apply=True);self.assertTrue((self.root/'.claude/skills/eh-prune/SKILL.md').exists());self.assertTrue(self.op('status')['rollback_available'])
        self.op('rollback',apply=True);self.assertFalse((self.root/'.claude/skills/eh-prune/SKILL.md').exists());self.assertFalse(self.op('status')['rollback_available'])
        self.op('uninstall',apply=True);self.assertFalse(self.op('status')['managed']);self.assertEqual(mem.read_text(),'mine');self.assertEqual(external.read_text(),'mine')
    def test_adopt_exact_previous(self):
        old=Path(self.tmp.name)/'old';old.mkdir();shutil.copytree(ROOT/'runtime',old/'runtime');(old/'VERSION').write_text('2.10.0')
        rule=old/'runtime/rules/eh-runtime.md';rule.write_text('previous verified rule\n')
        m,entries=manage.bundle('codex',['lean'],False,old)
        for k,v in entries.items():p=self.root/k;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(v)
        self.op('adopt','codex',previous=old,apply=True);self.assertEqual(self.op('status','codex')['version'],'2.10.0')
        self.op('upgrade','codex',apply=True);self.assertEqual(self.op('status','codex')['version'],'3.4.0');self.op('rollback','codex',apply=True)
        self.assertEqual((self.root/'AGENTS.md').read_text(),'previous verified rule\n')
    def test_recover_interrupted_install(self):
        original=manage.replace;calls=0
        def fail(root,name,expected,new):
            nonlocal calls
            calls+=1
            if calls==2:raise OSError('simulated interruption')
            return original(root,name,expected,new)
        with patch.object(manage,'replace',side_effect=fail):
            with self.assertRaises(OSError):self.op('install',apply=True)
        self.assertTrue((self.root/manage.journal_path('claude')).exists())
        with self.assertRaises(ValueError):self.op('upgrade',apply=True)
        self.op('recover',apply=True);self.assertFalse(self.op('status')['managed']);self.op('install',apply=True)
    def test_manifest_path_validation(self):
        self.op('install',apply=True);p=self.root/manage.manifest_path('claude');d=json.loads(p.read_text());d['files']['README.md']='0'*64;p.write_text(json.dumps(d))
        with self.assertRaises(ValueError):self.op('uninstall',apply=True)
    def test_symlink_conflict(self):
        outside=Path(self.tmp.name)/'outside';outside.mkdir()
        try:(self.root/'.claude').symlink_to(outside,target_is_directory=True)
        except OSError:self.skipTest('symlink unavailable')
        with self.assertRaises(ValueError):self.op('install',apply=True)
        self.assertEqual(list(outside.iterdir()),[])
    @unittest.skipUnless(shutil.which('git'),'Git unavailable')
    def test_local_memory_protection(self):
        subprocess.run(['git','init','-q',str(self.root)],check=True,capture_output=True)
        self.op('protect-memory',apply=True);self.assertIn('/.leanweft/',(self.root/'.git/info/exclude').read_text());self.assertFalse((self.root/'.gitignore').exists())
        self.assertTrue(self.op('doctor')['memory_ignored'])
        f=self.root/'.leanweft/STATE.md';f.parent.mkdir(exist_ok=True);f.write_text('sample');subprocess.run(['git','-C',str(self.root),'add','-f',str(f)],check=True,capture_output=True)
        with self.assertRaises(ValueError):self.op('protect-memory',apply=True)

    @unittest.skipUnless(shutil.which('git'),'Git unavailable')
    def test_monitor_preview_apply_idempotence_and_local_protection(self):
        subprocess.run(['git','init','-q',str(self.root)],check=True,capture_output=True)
        self.op('install',apply=True)
        with self.assertRaises(ValueError): self.op('monitor')
        preview=self.op('monitor',protect_local_flag=True)
        self.assertFalse(preview['applied']);self.assertFalse((self.root/'.claude/settings.local.json').exists())
        self.op('monitor',protect_local_flag=True,apply=True)
        settings=json.loads((self.root/'.claude/settings.local.json').read_text())
        self.assertEqual(settings['foo'] if 'foo' in settings else None,None)
        self.assertTrue(self.op('monitor')['changed'] is False)
        before=(self.root/'.git/info/exclude').read_text()
        self.op('monitor',protect_local_flag=True,apply=True)
        self.assertEqual(before,(self.root/'.git/info/exclude').read_text())

    def test_monitor_rejects_codex_duplicate_json_and_conflict(self):
        self.op('install',apply=True)
        with self.assertRaises(ValueError): self.op('monitor','codex')
        p=self.root/'.claude/settings.local.json';p.parent.mkdir(parents=True,exist_ok=True)
        p.write_text('{"x":1,"x":2}',encoding='utf-8')
        with self.assertRaises(ValueError): self.op('monitor')
