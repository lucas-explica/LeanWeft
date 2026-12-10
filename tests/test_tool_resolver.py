import importlib.util
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('lw_tools', ROOT/'tools/tool_resolver.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)

class ToolResolverTests(unittest.TestCase):
    def ids(self, names, need, **kw):
        return [t['tool'] for t in m.resolve(names,need,**kw)['candidates']]
    def test_catalog_valid(self):
        c=m.load_catalog(); ids=[t['id'] for t in c['tools']]
        self.assertEqual(len(set(ids)),len(ids));self.assertGreaterEqual(len(c['languages']),15)
        for t in c['tools']:
            self.assertTrue(set(t['languages']) <= set(c['languages'])|{'*'})
            self.assertTrue(set(t['needs']) <= set(m.NEEDS));self.assertTrue(t['source'].startswith('https://'))
    def test_native_first_for_dotnet_go_rust(self):
        for f,t in [('App.csproj','dotnet-analyzers'),('go.mod','go-vet'),('Cargo.toml','cargo-clippy'),('pubspec.yaml','dart-analyze')]:
            self.assertEqual(self.ids([f],'lint')[0],t)
    def test_stack_specific_only(self):
        self.assertEqual(self.ids(['pyproject.toml'],'lint'),['ruff'])
        self.assertEqual(self.ids(['package.json'],'dead-code'),['knip'])
        self.assertEqual(self.ids(['pom.xml'],'architecture'),['archunit'])
        self.assertNotIn('ruff',self.ids(['App.csproj'],'lint'))
    def test_unknown_and_planned_stack(self):
        self.assertEqual(self.ids(['README.md'],'lint'),[])
        self.assertEqual(self.ids(['README.md'],'lint',language='go')[0],'go-vet')
        self.assertTrue(m.resolve(['build.gradle.kts'],'lint')['ambiguous_gradle'])
    def test_config_signal_is_not_installation(self):
        r=m.resolve(['go.mod','staticcheck.conf'],'lint');self.assertEqual(r['candidates'][0]['tool'],'staticcheck')
        self.assertEqual(r['candidates'][0]['status'],'check-existing');self.assertFalse(r['automatic_install'])
    def test_verified_reuse_suppresses_new_candidates(self):
        r=m.resolve(['go.mod'],'lint',existing=['staticcheck']);self.assertEqual(len(r['candidates']),1)
        self.assertEqual(r['candidates'][0]['status'],'reuse-reviewed')
    def test_multilanguage_no_unrelated_candidates(self):
        r=m.resolve(['Cargo.toml','App.csproj'],'lint');self.assertEqual(set(r['languages']),{'rust','dotnet'})
        self.assertEqual(set(t['tool'] for t in r['candidates']),{'cargo-clippy','dotnet-analyzers'})
    def test_growth_language_independent(self):
        self.assertEqual(self.ids([],'growth'),['git-growth'])
    def test_lifecycle_capabilities_are_need_gated(self):
        self.assertEqual(self.ids(['App.csproj'],'navigation')[0],'native-symbols')
        self.assertEqual(self.ids(['README.md'],'navigation'),[])
        self.assertEqual(self.ids(['openapi.yaml'],'api-compatibility')[0],'oasdiff')
        self.assertIn('axe-core',self.ids(['App.csproj'],'accessibility'))
        self.assertNotIn('playwright',self.ids(['App.csproj'],'lint'))

    def test_scope_bounded_and_no_reads(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);(p/'backend').mkdir();(p/'backend/go.mod').write_text('PRIVATE')
            self.assertEqual(m.inspect_scope(p,'.'),[])
            self.assertEqual(m.inspect_scope(p,'backend'),['go.mod'])
            for scope in ('../','/','node_modules','.git'):
                with self.assertRaises(ValueError):m.inspect_scope(p,scope)
            before=(p/'backend/go.mod').read_bytes();self.assertEqual(before,b'PRIVATE')

    def test_scope_rejects_rooted_and_escaping_links(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp); (p/'inside').mkdir(); outside=Path(tmp).parent/'leanweft-outside'
            outside.mkdir(exist_ok=True)
            try:
                for rooted in (str(Path('/')), Path('/').anchor, 'C:/', r'\\server\share'):
                    with self.subTest(rooted=rooted), self.assertRaises(ValueError): m.inspect_scope(p, rooted)
                try:
                    (p/'escape').symlink_to(outside, target_is_directory=True)
                except OSError as exc:
                    if getattr(exc, 'winerror', None) == 1314:
                        self.skipTest('Windows symlink privilege is unavailable')
                    raise
                with self.assertRaises(ValueError): m.inspect_scope(p, 'escape')
            finally:
                outside.rmdir()
    def test_large_scope_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)
            for i in range(m.LIMIT+1):(p/str(i)).touch()
            with self.assertRaises(ValueError):m.inspect_scope(p,'.')
    def test_optional_install_both_platforms(self):
        for target,base in [('claude','.claude'),('codex','.agents')]:
            with self.subTest(target=target), tempfile.TemporaryDirectory() as tmp:
                subprocess.run([sys.executable,str(ROOT/'install.py'),'--project',tmp,'--target',target,'--skills','tools'],check=True,capture_output=True)
                p=Path(tmp)/base/'skills/eh-tools';self.assertTrue((p/'references/catalog.json').is_file())
                self.assertEqual((p/'references/catalog.json').read_bytes(),m.CATALOG.read_bytes())
                self.assertFalse((Path(tmp)/'tools').exists())
