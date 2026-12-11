#!/usr/bin/env python3
"""Optional offline, non-overwriting installer for LeanWeft."""
import argparse
import ast
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
PROFILE = Path('.leanweft/PROJECT.md')
HEADINGS = ('## Stack and boundaries', '## Conventions and contracts', '## Checks', '## Risks and unknowns', '## Learning policy')
LEAN = ('solve',)
CORE = ('solve', 'discover', 'architect', 'plan', 'init', 'implement', 'test', 'review', 'security', 'deliver', 'learn', 'onboard')
LEGACY_LEAN = ('orchestrate', 'solve', 'discover', 'architect', 'init', 'learn')
EXPLICIT = b'policy:\n  allow_implicit_invocation: false\n'


def safe(root, rel):
    if rel.is_absolute() or '..' in rel.parts:
        return False
    chain = [root] + [root.joinpath(*rel.parts[:i]) for i in range(1, len(rel.parts)+1)]
    return not any(x.is_symlink() for x in chain) and all(not x.exists() or x.is_dir() for x in chain[:-1])


def digest(data):
    return hashlib.sha256(data).hexdigest()


def atomic_new(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp = tempfile.mkstemp(prefix='.lw-install-', dir=path.parent)
    try:
        with os.fdopen(fd, 'wb') as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.link(temp, path)
    finally:
        os.unlink(temp)


def validate_profile(root):
    if not safe(root, PROFILE) or not (root / PROFILE).is_file():
        raise ValueError('Missing or unsafe profile; no removal')
    profile = (root / PROFILE).read_text(encoding='utf-8')
    if not all(profile.count(h) == 1 for h in HEADINGS) or '[verified fact' in profile:
        raise ValueError('Profile incomplete; no removal')
    for h in HEADINGS:
        if not profile.split(h, 1)[1].split('\n## ', 1)[0].strip():
            raise ValueError('Empty profile section: '+h)
    policy = profile.split(HEADINGS[-1], 1)[1]
    flags = [line.strip() for line in policy.splitlines() if line.strip() in ('- Writes: enabled', '- Writes: disabled')]
    if len(flags) != 1:
        raise ValueError('Profile must contain exactly one explicit learning policy')


def layout(target):
    base = Path('.claude' if target == 'claude' else '.agents')
    return base / 'skills', base / 'eh/setup-receipt.json'


def check_shared_owner(root, target):
    # Codex and Antigravity share .agents/skills and AGENTS.md.
    if target not in ('codex', 'antigravity'):
        return
    other = 'antigravity' if target == 'codex' else 'codex'
    for rel in (Path(f'.leanweft/managed-{other}.json'), Path(f'.leanweft/transaction-{other}.json')):
        if not safe(root, rel) or (root / rel).exists():
            raise ValueError('Shared runtime owned or pending for '+other+'; reuse it or reconcile ownership first')


def skill_files(target, skills, text):
    rel = skills / 'SKILL.md'
    if target == 'claude':
        return {rel: text.encode('utf-8')}
    _, header, body = text.split('---', 2)
    # Only portable frontmatter; manual-invocation policy is native Codex metadata.
    fields = [line for line in header.splitlines() if line.startswith(('name:', 'description:'))]
    content = '---\n'+'\n'.join(fields)+'\n---'+body.replace('$ARGUMENTS', '[task supplied by user]')
    entries = {rel: content.encode('utf-8')}
    if target == 'codex' and 'disable-model-invocation: true' in header:
        entries[skills / 'agents/openai.yaml'] = EXPLICIT
    return entries


def codex_agent(text):
    _, header, body = text.split('---', 2)
    fields = dict(line.split(': ', 1) for line in header.splitlines() if ': ' in line)
    # Native TOML role, with no privilege overrides. Parent policy remains authoritative.
    quote = lambda s: json.dumps(s, ensure_ascii=False)
    return ('name = '+quote(fields['name'])+'\ndescription = '+quote(fields['description'])+'\ndeveloper_instructions = '+quote(body.strip()+' No edits, shell, network, secrets, delegation or permission changes. If safe read-only tools are unavailable, return a blocker.')+'\n').encode('utf-8')


def setup_entries(target, root):
    skills, receipt = layout(target)
    args = [sys.executable, str(ROOT/'install.py'), '--project', str(root), '--target', target, '--finalize']
    cmd = subprocess.list2cmdline(args) if os.name == 'nt' else shlex.join(args)
    data = ('---\nname: eh-setup\ndescription: One-shot project initialization\ndisable-model-invocation: true\n---\n\n'+(ROOT/'setup/BOOTSTRAP.md').read_text(encoding='utf-8')+'\nFinalize command (print for the user to run after review):\n```bash\n'+cmd+'\n```\n\nOptions: $ARGUMENTS\n')
    entries = skill_files(target, skills/'eh-setup', data)
    record = {'version': 4, 'target': target, 'files': {r.as_posix(): digest(d) for r,d in entries.items()}}
    return {receipt: json.dumps(record, sort_keys=True).encode('utf-8'), **entries}


def finalize(root, target, dry):
    skills, receipt = layout(target)
    expected = set(skill_files(target, skills/'eh-setup', '---\nname: eh-setup\ndescription: Setup\ndisable-model-invocation: true\n---\n').keys())
    if not all(safe(root,r) for r in expected | {receipt}):
        raise ValueError('Unsafe setup path; no removal')
    validate_profile(root)
    if not any((root/r).exists() for r in expected | {receipt}):
        print('Already finalized; profile preserved.'); return
    record = json.loads((root/receipt).read_text(encoding='utf-8'))
    hashes = record.get('files')
    if record.get('version') != 4 or record.get('target') != target or not isinstance(hashes,dict) or set(hashes) != {r.as_posix() for r in expected}:
        raise ValueError('Invalid receipt; no removal')
    # Verify all surviving files before touching any of them. Missing files permit interrupted finalize recovery.
    for r in expected:
        path = root/r
        if path.exists() and (not path.is_file() or digest(path.read_bytes()) != hashes[r.as_posix()]):
            raise ValueError('Setup modified; no removal: '+str(r))
    for r in sorted(expected, key=str):
        path = root/r
        if path.exists():
            print('WOULD REMOVE:' if dry else 'REMOVE:',path)
            if not dry: path.unlink()
    print('WOULD REMOVE:' if dry else 'REMOVE:',root/receipt)
    if not dry:
        (root/receipt).unlink()
        for folder in (skills/'eh-setup/agents',skills/'eh-setup'):
            try: (root/folder).rmdir()
            except OSError: pass
    print('Runtime and project profile preserved.')


def core_for_source(source):
    # Adoption must render the historical profile, never execute the old installer.
    if source.resolve() == ROOT.resolve():
        return CORE
    try:
        tree = ast.parse((source/'install.py').read_text(encoding='utf-8'))
        assignments = [node.value for node in tree.body if isinstance(node, ast.Assign)
                       and any(isinstance(t, ast.Name) and t.id == 'CORE' for t in node.targets)]
        if len(assignments) != 1:
            raise ValueError('Missing or ambiguous CORE')
        names = ast.literal_eval(assignments[0])
        if not isinstance(names, (tuple, list)) or not names or not all(
                isinstance(n, str) and re.fullmatch(r'[a-z0-9-]+', n) for n in names):
            raise ValueError('Invalid historical CORE')
        return tuple(names)
    except (OSError, SyntaxError, TypeError, ValueError) as exc:
        raise ValueError('Cannot resolve historical core; select exact prior skills') from exc


def runtime_entries(target, requested, agents=False, source=ROOT):
    if target not in ('claude', 'codex', 'antigravity'):
        raise ValueError('Unknown target')
    skills, receipt = layout(target)
    runtime = source/'runtime'
    native_ref = runtime/'skills/eh-solve/references/native-capabilities.md'
    if target == 'antigravity' and (requested not in (['lean'], ['solve']) or agents or not native_ref.is_file()):
        raise ValueError('Antigravity requires a supported source and router-only lean/solve profile; stages are bundled on demand, no native specialists')
    known = {d.name[3:]: d/'SKILL.md' for d in (runtime/'skills').iterdir() if d.is_dir() and re.fullmatch(r'eh-[a-z0-9-]+',d.name)}
    legacy = not (runtime/'skills/eh-solve/references/capabilities.md').is_file()
    # Core may be combined with explicit extras; lean remains a standalone profile.
    if 'core' in requested:
        if 'lean' in requested or 'all' in requested: raise ValueError('Choose one profile')
        if not (runtime/'skills/eh-security/SKILL.md').is_file(): raise ValueError('Source predates core; select exact prior skills')
        names = sorted(set(core_for_source(source)) | (set(requested)-{'core'}))
    else:
        names = sorted(known) if requested==['all'] else sorted(LEGACY_LEAN if legacy else LEAN) if requested==['lean'] else sorted(set(requested))
    if any(n not in known for n in names): raise ValueError('Known skills: '+', '.join(sorted(known)))
    entries = {}
    for n in names:
        entries.update(skill_files(target, skills/('eh-'+n), known[n].read_text(encoding='utf-8')))
        # Bundled reference material stays on disk until an optional skill asks for it.
        refs = (runtime/'skills/eh-solve/references') if n == 'orchestrate' and not legacy else known[n].parent / 'references'
        if 'solve' not in names:
            shared_names = (['greenfield.md'] if n in ('discover', 'architect', 'init') else []) + (['security.md'] if n in ('architect', 'implement', 'review', 'deliver', 'security') else [])
            if n == 'onboard': shared_names.append('onboarding.md')
            if n in ('prune', 'review', 'security'): shared_names.append('native-capabilities.md')
            for name in shared_names:
                shared = runtime/'skills/eh-solve/references'/name
                if shared.is_file():
                    if shared.is_symlink(): raise ValueError('Unsafe bundled reference: '+str(shared))
                    entries[skills/('eh-'+n)/'references'/name] = shared.read_bytes()
        if refs.is_dir():
            for ref in sorted([*refs.glob('*.md'), *refs.glob('catalog.json')]):
                if ref.is_symlink() or not ref.is_file():
                    raise ValueError('Unsafe bundled reference: '+str(ref))
                entries[skills/('eh-'+n)/'references'/ref.name] = ref.read_bytes()
    # Only new sources use this layout; exact historical adoption stays unchanged.
    # Missing core stages are data references, not discoverable skills or agents.
    router = 'solve' if 'solve' in names else 'orchestrate' if 'orchestrate' in names else None
    if router and native_ref.is_file():
        base = skills/('eh-'+router)/'references'
        for n in sorted((set(core_for_source(source)) | {'prune'}) - set(names) - {'solve'}):
            stage = known[n]
            if stage.is_symlink() or not stage.is_file():
                raise ValueError('Unsafe bundled stage: '+str(stage))
            entries[base/('stage-'+n+'.md')] = stage.read_bytes()
        if 'prune' not in names:
            entropy = known['prune'].parent/'references/entropy.md'
            if entropy.is_symlink() or not entropy.is_file():
                raise ValueError('Unsafe bundled reference: '+str(entropy))
            entries[base/'entropy.md'] = entropy.read_bytes()
    # Source marker preserves exact rendering for historical adoption. Resolver
    # instructions are data references, never additional discoverable skills.
    if router and (runtime/'skills/eh-solve/references/capability-management.md').is_file():
        base = skills/('eh-'+router)/'references'
        for n, filenames in (('skills', ('providers.md', 'evaluation.md', 'security.md')),
                             ('tools', ('catalog.json', 'review.md'))):
            if n in names:
                continue
            stage = known[n]
            if stage.is_symlink() or not stage.is_file():
                raise ValueError('Unsafe bundled stage: '+str(stage))
            # Keep the canonical body; only rebase its local Markdown links.
            body = stage.read_text(encoding='utf-8').replace('](references/', ']('+n+'-')
            entries[base/('stage-'+n+'.md')] = body.encode('utf-8')
            for filename in filenames:
                ref = stage.parent/'references'/filename
                if ref.is_symlink() or not ref.is_file():
                    raise ValueError('Unsafe bundled reference: '+str(ref))
                entries[base/(n+'-'+filename)] = ref.read_bytes()
    rules = (runtime/'rules/eh-runtime.md').read_bytes()
    if target=='claude':
        entries[Path('.claude/rules/eh-runtime.md')] = rules
    else:
        # Never append to or replace user-owned AGENTS.md; require a reviewed manual merge.
        entries[Path('AGENTS.md')] = rules
    if agents:
        for f in sorted((runtime/'agents').glob('*.md')):
            if target=='claude': entries[Path('.claude/agents')/f.name] = f.read_bytes()
            else: entries[Path('.codex/agents')/(f.stem+'.toml')] = codex_agent(f.read_text(encoding='utf-8'))
    return entries


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    g = parser.add_mutually_exclusive_group(required=True)
    g.add_argument('--project', type=Path)
    g.add_argument('--global', dest='global_scope', action='store_true')
    parser.add_argument('--target', choices=('claude','codex','antigravity'), default='claude')
    parser.add_argument('--skills', nargs='+', help='core (default for Claude/Codex), lean (default for Antigravity), all, or explicit skill names')
    parser.add_argument('--agents', action='store_true')
    parser.add_argument('--setup', action='store_true')
    parser.add_argument('--finalize', action='store_true')
    parser.add_argument('--dry-run', action='store_true')
    a = parser.parse_args()
    if a.global_scope and (a.setup or a.finalize or a.target!='claude'):
        parser.error('Global mode supports Claude runtime only; use project mode for other targets/setup')
    if a.target == 'antigravity' and (a.setup or a.finalize): parser.error('Antigravity setup/finalize is not supported; use copy-only setup')
    if a.setup and a.finalize: parser.error('Choose setup or finalize')
    if a.project and (not a.project.is_dir() or a.project.is_symlink()): parser.error('Project must be an existing non-symlink directory')
    root = Path.home() if a.global_scope else a.project.resolve()
    check_shared_owner(root, a.target)
    if a.finalize: finalize(root,a.target,a.dry_run); return
    skills, receipt = layout(a.target)
    entries = runtime_entries(a.target, a.skills or (['lean'] if a.target == 'antigravity' else ['core']), a.agents)
    if a.setup:
        pending = setup_entries(a.target, root)
        if not all(safe(root,r) for r in set(pending)|{PROFILE}): raise ValueError('Unsafe setup path')
        if (root/PROFILE).exists() and not any((root/r).exists() for r in pending):
            validate_profile(root); print('Existing initialized profile; setup not reinstalled.')
        else:
            if any((root/r).exists() for r in pending):
                if not (root/receipt).is_file() or (root/receipt).read_bytes()!=pending[receipt]:
                    raise ValueError('Unrecognized pending setup; review manually')
            entries.update(pending)
    conflicts = []
    for r,data in entries.items():
        f = root/r
        if not safe(root,r) or (f.exists() and (not f.is_file() or f.read_bytes()!=data)):
            conflicts.append(str(f))
    if conflicts:
        raise ValueError('Conflicting or unsafe paths; no files written:\n'+'\n'.join(conflicts)+'\nReview and merge manually or use copy-only mode.')
    for r,data in entries.items():
        f=root/r
        if f.exists(): print('UNCHANGED:',f); continue
        print('WOULD COPY:' if a.dry_run else 'COPY:',f)
        if not a.dry_run: atomic_new(f,data)
    print('Start/reload target agent. If native invocation is unavailable, use docs/prompts.md.')

if __name__=='__main__':
    try: main()
    except (OSError,ValueError,AttributeError,KeyError) as e: sys.exit('Error: '+str(e))
