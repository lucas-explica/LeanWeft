from pathlib import Path
import importlib.util
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('growth_report', ROOT/'tools/growth_report.py')
growth = importlib.util.module_from_spec(spec)
spec.loader.exec_module(growth)


@unittest.skipUnless(shutil.which('git'), 'Git not installed')
class GrowthTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.git('init', '-q')
        self.git('config','user.email','test@example.invalid')
        self.git('config','user.name','Test')
        self.git('config','core.autocrlf','false')
        self.git('config','commit.gpgsign','false')
        self.write('a.txt','one\ntwo\n')
        self.write('delete.txt','gone\n')
        self.write('.gitignore','ignored.txt\n')
        self.git('add','.')
        self.git('commit','-qm','base')
        self.base = self.git('rev-parse','HEAD').decode().strip()

    def git(self,*args):
        return subprocess.run(['git','-C',str(self.root),*args],check=True,capture_output=True).stdout

    def write(self,name,text):
        (self.root/name).write_bytes(text.encode())

    def test_clean(self):
        r = growth.report(self.root,self.base)
        self.assertEqual(r['tracked_changed_paths'],0)
        self.assertEqual(r['untracked_paths'],0)

    def test_worktree_staged_untracked_and_ignored(self):
        self.write('a.txt','one\ntwo\nthree\n')
        self.write('package.json','{}\n')
        self.git('add','package.json')
        (self.root/'delete.txt').unlink()
        self.write('ignored.txt','ignored\n')
        self.write('private file.txt','not measured\n')
        before = self.git('status','--porcelain')
        r = growth.report(self.root,self.base)
        self.assertEqual((r['tracked_changed_paths'],r['tracked_added_paths'],r['tracked_deleted_paths']), (3,1,1))
        self.assertEqual((r['tracked_text_lines_added'],r['tracked_text_lines_deleted'],r['tracked_text_net_lines']),(2,1,1))
        self.assertEqual(r['untracked_paths'],1)
        self.assertEqual(r['tracked_manifest_path_hints'],1)
        self.assertFalse(r['untracked_contents_measured'])
        self.assertEqual(self.git('status','--porcelain'),before)

    def test_commits_exclude_worktree(self):
        self.write('new file.txt','x\n')
        self.git('add','.')
        self.git('commit','-qm','next')
        self.write('a.txt','later\n')
        self.write('untracked.txt','later\n')
        r = growth.report(self.root,self.base,'HEAD')
        self.assertEqual(r['tracked_added_paths'],1)
        self.assertEqual(r['tracked_text_net_lines'],1)
        self.assertEqual(r['untracked_paths'],0)
        self.assertEqual(r['comparison'],'commits')

    def test_binary_and_rename(self):
        (self.root/'a.txt').rename(self.root/'renamed.txt')
        (self.root/'binary.dat').write_bytes(b'\x00\xff\x00')
        self.git('add','-A')
        r = growth.report(self.root,self.base)
        self.assertEqual(r['binary_paths_without_line_counts'],1)
        self.assertEqual((r['tracked_added_paths'],r['tracked_deleted_paths']),(2,1))
        self.assertEqual(r['tracked_text_net_lines'],0)

    def test_invalid_base_and_subdir(self):
        with self.assertRaises(subprocess.CalledProcessError):
            growth.report(self.root,'--not-a-ref')
        sub = self.root/'sub'; sub.mkdir()
        with self.assertRaises(ValueError):
            growth.report(sub,self.base)

    def test_path_with_tab_if_supported(self):
        import os
        if os.name == 'nt': self.skipTest('Windows disallows tab in filenames')
        self.write('a\tb.txt','line\n')
        self.git('add','.')
        self.assertEqual(growth.report(self.root,self.base)['tracked_added_paths'],1)
