#!/usr/bin/env python3
"""Bounded, read-only stack/capability triage. No installs, executable discovery or network."""
import argparse
from fnmatch import fnmatchcase
import json
from pathlib import Path, PureWindowsPath
import sys

CATALOG = Path(__file__).resolve().parents[1]/'runtime/skills/eh-tools/references/catalog.json'
LIMIT = 512
NEEDS = ('lint','typecheck','test','dead-code','dependencies','duplication','complexity','architecture','security','growth','navigation','api-compatibility','ui','accessibility','supply-chain','secrets','load-test','harness-config','harness-security','skill-security','container-security','dynamic-security')


def load_catalog():
    return json.loads(CATALOG.read_text(encoding='utf-8'))


def matches(names, patterns):
    return sorted(n for n in names if any(fnmatchcase(n,p) for p in patterns))


def inspect_scope(project, scope):
    project, scope = Path(project), Path(scope)
    if (project.is_symlink() or not project.is_dir() or scope.anchor or PureWindowsPath(scope).anchor or '..' in scope.parts):
        raise ValueError('Expected existing project and safe relative scope')
    root = project.resolve()
    folder = root
    for part in scope.parts:
        if part.startswith('.') or part in ('node_modules','vendor','target','dist','build','__pycache__'):
            raise ValueError('Hidden/generated scope not supported')
        folder /= part
        # resolve() also detects Windows junctions and drive/UNC escapes.
        try:
            resolved = folder.resolve()
            resolved.relative_to(root)
        except ValueError:
            raise ValueError('Scope must remain inside project')
        if folder.is_symlink(): raise ValueError('Symlink scope not supported')
    if not folder.is_dir(): raise ValueError('Scope does not exist')
    names = []
    for i, p in enumerate(folder.iterdir()):
        if i >= LIMIT: raise ValueError('Scope exceeds 512 entries; select a narrower scope')
        if not p.is_symlink() and (p.is_file() or (p.is_dir() and p.suffix == '.xcodeproj')):
            names.append(p.name)
    return names


def resolve(names, need, language=None, existing=(), catalog=None):
    catalog = catalog or load_catalog()
    if need not in NEEDS: raise ValueError('Unknown capability')
    known = catalog['languages']; tools = catalog['tools']
    if language and language not in known: raise ValueError('Unknown catalog language')
    detected = {lang: matches(names, patterns)[:3] for lang,patterns in known.items()}
    detected = {k:v for k,v in detected.items() if v}
    # Explicit language is caller-attested (e.g. approved greenfield plan), not verified detection.
    selected = [language] if language else sorted(detected)
    if need in ('growth','api-compatibility','ui','accessibility','secrets','load-test','harness-config','harness-security','skill-security','container-security','dynamic-security'): selected = ['*']
    if need == 'supply-chain' and not selected: selected = ['*']
    if need == 'navigation' and not selected: return {'need':need,'languages':[],'basis':'no verified language','candidates':[],'automatic_install':False,'note':'Verify the project language and existing native navigation first.'}
    existing = set(existing)
    if existing - {t['id'] for t in tools}: raise ValueError('Unknown existing catalog tool')
    if len(selected) > 3: raise ValueError('Multiple stacks: specify one language or narrower scope')
    result=[]
    for lang in selected:
        candidates = [t for t in tools if need in t['needs'] and (lang in t['languages'] or '*' in t['languages'])]
        # Existing is caller-attested for this scope/capability, never inferred from a config file.
        reused = [t for t in candidates if t['id'] in existing]
        pool = reused or sorted(candidates,key=lambda t:(not bool(matches(names,t['signals'])), t['kind']=='external'))
        for t in pool[:2]:
            status = ('reuse-reviewed' if t['id'] in existing else 'check-existing' if t['kind'] != 'external' or matches(names,t['signals']) else 'optional-candidate')
            result.append({'language':lang,'tool':t['id'],'status':status,'kind':t['kind'],'report':t['report'],'source':t['source']})
    return {'need':need,'languages':selected,'basis':'caller-attested language' if language else 'top-level file-name hints only',
            'ambiguous_gradle':bool(matches(names,['build.gradle','build.gradle.kts'])) and not any(x in selected for x in ('java','kotlin')),
            'candidates':result[:5],'automatic_install':False,
            'note':'Hints only; verify project config, actual coverage, installed version and permissions. No candidate is an install recommendation by itself.'}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--project',type=Path,required=True);p.add_argument('--scope',default='.')
    p.add_argument('--need',choices=NEEDS,required=True)
    p.add_argument('--language',choices=sorted(load_catalog()['languages']))
    p.add_argument('--existing',action='append',default=[],help='Caller-verified usable catalog tool ID for this scope/need; repeatable')
    a=p.parse_args()
    try:
        print(json.dumps(resolve(inspect_scope(a.project,a.scope),a.need,a.language,a.existing),indent=2))
    except (OSError,ValueError): sys.exit('Tool triage unavailable: use a safe narrower scope or verified language/config; no installation performed.')

if __name__=='__main__': main()
