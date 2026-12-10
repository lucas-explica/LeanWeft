#!/usr/bin/env python3
"""Optional offline text-only skill snapshot/review. Not a security scanner."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys
import unicodedata

MAX_FILES = 24
MAX_BYTES = 128 * 1024
NAME = re.compile(r'[a-z0-9]+(?:-[a-z0-9]+)*\Z')
SEGMENT = re.compile(r'[A-Za-z0-9][A-Za-z0-9_.-]*\Z')
RESERVED = {'CON','PRN','AUX','NUL',*(f'COM{i}' for i in range(1,10)),*(f'LPT{i}' for i in range(1,10))}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def safe_segment(name):
    return bool(SEGMENT.fullmatch(name)) and not name.endswith('.') and name.split('.')[0].upper() not in RESERVED


def snapshot(root):
    if root.is_symlink() or not root.is_dir():
        raise ValueError('Expected a non-symlink staged directory')
    files, seen, total = {}, set(), 0
    pending = [root]
    while pending:
        folder = pending.pop()
        for p in sorted(folder.iterdir()):
            rel = p.relative_to(root).as_posix()
            if not safe_segment(p.name) or p.is_symlink() or rel.casefold() in seen:
                raise ValueError('Unsafe path: '+rel)
            seen.add(rel.casefold())
            if len(seen) > MAX_FILES * 2:
                raise ValueError('Too many paths for bounded review')
            if p.is_dir():
                if rel.split('/')[0] != 'references':
                    raise ValueError('Only references/ folders supported: '+rel)
                pending.append(p); continue
            if not p.is_file() or (p.suffix.lower() not in ('.md','.txt') and p.name not in ('LICENSE','NOTICE')):
                raise ValueError('Unsupported file: '+rel)
            if p.stat().st_mode & 0o111 and sys.platform != 'win32':
                raise ValueError('Executable file: '+rel)
            with p.open('rb') as f:
                data = f.read(MAX_BYTES + 1)
            total += len(data)
            if total > MAX_BYTES or len(files) >= MAX_FILES:
                raise ValueError('Snapshot exceeds review budget')
            text = data.decode('utf-8')
            if any(unicodedata.category(c) in ('Cc','Cf') and c not in '\n\r\t' for c in text):
                raise ValueError('Control or invisible format character: '+rel)
            files[rel] = data
    if 'SKILL.md' not in files:
        raise ValueError('Missing SKILL.md')
    text = files['SKILL.md'].decode().replace('\r\n','\n')
    if not text.startswith('---\n') or '\n---\n' not in text[4:]:
        raise ValueError('Expected simple frontmatter')
    header, body = text[4:].split('\n---\n',1)
    fields = {}
    for line in header.splitlines():
        key, sep, value = line.partition(': ')
        if not sep or key not in ('name','description') or key in fields or not value.strip() or value.strip()[0] in '|>&*!{[\"\'':
            raise ValueError('Only simple name/description frontmatter supported; review manually')
        fields[key] = value.strip()
    name = fields.get('name','')
    if not NAME.fullmatch(name) or len(name)>64 or name.startswith('eh-') or name != root.name or 'description' not in fields or len(fields['description'])>1024 or not safe_segment(name):
        raise ValueError('Invalid, reserved or mismatched skill name/description')
    manifest = [{'path': p,'bytes':len(data),'sha256':sha(data)} for p,data in sorted(files.items())]
    digest = sha(json.dumps(manifest,sort_keys=True,separators=(',',':')).encode())
    return name, files, manifest, digest


def install(source, project, target, expected):
    name, files, manifest, digest = snapshot(source)
    if digest != expected:
        raise ValueError('Snapshot changed or digest not approved')
    if project.is_symlink() or not project.is_dir():
        raise ValueError('Expected existing non-symlink project')
    root = project.resolve()
    # Refuse cross-platform project name collisions; no global changes.
    for base in ('.claude','.agents'):
        for path in (root/base, root/base/'skills', root/base/'skills'/name):
            if path.is_symlink() or (path.exists() and not path.is_dir()):
                raise ValueError('Unsafe target: '+str(path))
        if (root/base/'skills'/name).exists():
            raise ValueError('Existing skill name: '+name)
    dest = root/('.claude' if target=='claude' else '.agents')/'skills'/name
    payload = dict(files)
    if target == 'claude':
        text = files['SKILL.md'].decode().replace('\r\n','\n')
        header, body = text[4:].split('\n---\n',1)
        payload['SKILL.md'] = ('---\n'+header+'\ndisable-model-invocation: true\n---\n'+body).encode()
    else:
        payload['agents/openai.yaml'] = b'policy:\n  allow_implicit_invocation: false\n'
    # Exclusive creation; publish SKILL.md last so incomplete copies are not discoverable.
    dest.parent.mkdir(parents=True,exist_ok=True)
    dest.mkdir(exist_ok=False)
    created = []
    try:
        for rel in sorted(payload, key=lambda p: (p=='SKILL.md',p)):
            path = dest/rel
            path.parent.mkdir(parents=True,exist_ok=True)
            with path.open('xb') as f:
                created.append(path); f.write(payload[rel])
    except OSError:
        # Do not delete anything on a failure: report incomplete destination for manual review.
        raise ValueError('Incomplete installation; review '+str(dest))
    return {'source_sha256':digest,'destination':str(dest),'files':[{'path':p,'sha256':sha(d)} for p,d in sorted(payload.items())]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='mode',required=True)
    review = sub.add_parser('review'); review.add_argument('source',type=Path)
    apply = sub.add_parser('install'); apply.add_argument('source',type=Path); apply.add_argument('--project',required=True,type=Path); apply.add_argument('--target',required=True,choices=('claude','codex')); apply.add_argument('--sha256',required=True)
    a = parser.parse_args()
    if a.mode == 'review':
        name, files, manifest, digest = snapshot(a.source)
        result = {'name':name,'bytes':sum(len(x) for x in files.values()),'sha256':digest,'files':manifest,'warning':'Structural review only; inspect all content, provenance, license and target policy before approval.'}
    else:
        result = install(a.source,a.project,a.target,a.sha256)
    print(json.dumps(result,indent=2))


if __name__ == '__main__':
    try: main()
    except (OSError,ValueError) as e: sys.exit('Error: '+str(e))
