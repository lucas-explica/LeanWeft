from pathlib import Path
import re
import unittest

ROOT=Path(__file__).resolve().parents[1]
class StructureTests(unittest.TestCase):
    def test_manifest_and_invocation(self):
        skills=list((ROOT/'runtime/skills').glob('*/SKILL.md'));self.assertEqual(len(skills),22)
        automatic=[]
        for f in skills:
            self.assertTrue(f.read_text(encoding='utf-8').startswith('---\n'))
            header=f.read_text(encoding='utf-8').split('---',2)[1]
            self.assertIn('name: '+f.parent.name+'\n',header); self.assertIn('description:',header)
            if 'disable-model-invocation: true' not in header: automatic.append(f.parent.name)
        self.assertEqual(automatic,['eh-solve'])
    def test_local_doc_links(self):
        for f in ROOT.rglob('*.md'):
            for href in re.findall(r'\]\(([^)]+)\)',f.read_text(encoding='utf-8')):
                if '://' in href or href.startswith('#'):continue
                path=href.split('#',1)[0]
                if path:self.assertTrue((f.parent/path).exists(),f'{f.relative_to(ROOT)}: {href}')
    def test_clean_layout(self):
        self.assertEqual((ROOT/'VERSION').read_text().strip(),'3.4.0')
        self.assertFalse(any(' copy' in f.name for f in ROOT.rglob('*')))
        self.assertEqual(len(list((ROOT/'runtime/agents').glob('*.md'))),5)

    def test_public_readmes_share_navigation(self):
        names = ('README.md', 'README.pt-BR.md', 'README.es.md')
        links = []
        localized = {
            'docs/monitoring.pt-BR.md': 'docs/monitoring.md',
            'docs/monitoring.es.md': 'docs/monitoring.md',
        }
        for name in names:
            body = (ROOT / name).read_text(encoding='utf-8')
            self.assertTrue(body.startswith('# LeanWeft\n'))
            self.assertIn('https://github.com/lucas-explica/LeanWeft', body)
            self.assertIn('BOOTSTRAP.md', body)
            self.assertNotRegex(body, r'(?im)^#{1,3} (?:v(?:ersion|ersão|ersión)?\s*)?\d+\.\d+\b|^#{1,3} .*\(v\d+\.\d+[^)]*\)')
            links.append({localized.get(url, url) for url in re.findall(r'\]\(([^)]+)\)', body) if url not in names})
        self.assertEqual(links[0], links[1])
        self.assertEqual(links[0], links[2])

    def test_guides_are_not_release_histories(self):
        for path in (ROOT / 'docs').glob('*.md'):
            self.assertNotRegex(path.read_text(encoding='utf-8'),
                                r'(?im)^#{1,3} (?:v(?:ersion|ersão|ersión)?\s*)?\d+\.\d+\b|^#{1,3} .*\(v\d+\.\d+[^)]*\)', str(path))

    def test_no_duplicate_top_level_prompts(self):
        for path in (ROOT / 'prompts').glob('*.md'):
            canonical = ROOT / 'prompts' / 'standalone' / path.name
            if canonical.exists():
                self.assertNotEqual(path.read_bytes(), canonical.read_bytes(), str(path))
