#!/usr/bin/env python3
"""Optional local Git growth signals. No source output, LLM, or project writes."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

MANIFESTS = frozenset('package.json package-lock.json yarn.lock pnpm-lock.yaml pyproject.toml requirements.txt poetry.lock uv.lock Pipfile Pipfile.lock go.mod go.sum Cargo.toml Cargo.lock pom.xml build.gradle build.gradle.kts Gemfile Gemfile.lock composer.json composer.lock Directory.Packages.props'.split())


def git(project, *args):
    # No external diff or textconv; disable fsmonitor and optional index writes.
    env = dict(os.environ, GIT_OPTIONAL_LOCKS='0', GIT_TERMINAL_PROMPT='0', GIT_NO_LAZY_FETCH='1')
    # Do not let inherited repository/index overrides redirect the measurement.
    for key in ('GIT_DIR', 'GIT_WORK_TREE', 'GIT_INDEX_FILE', 'GIT_COMMON_DIR', 'GIT_PREFIX'):
        env.pop(key, None)
    p = subprocess.run(['git', '--no-pager', '-c', 'core.fsmonitor=false', '-C', str(project), *args],
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env, timeout=60, check=True)
    return p.stdout


def records(data):
    if data and not data.endswith(b'\0'):
        raise ValueError('Incomplete Git output')
    return data[:-1].split(b'\0') if data else []


def commit(project, ref):
    return git(project, 'rev-parse', '--verify', '--end-of-options', ref+'^{commit}').decode('ascii').strip()


def manifest(path):
    name = path.rsplit(b'/', 1)[-1].decode('utf-8', errors='replace')
    return name in MANIFESTS or name.endswith(('.csproj', '.fsproj', '.vbproj')) or (name.startswith('requirements') and name.endswith('.txt'))


def report(project, base, end=None):
    project = Path(project).resolve(strict=True)
    if not project.is_dir():
        raise ValueError('Project must be a directory')
    if git(project, 'rev-parse', '--show-prefix').strip():
        raise ValueError('Use the repository root')
    a = commit(project, base)
    b = commit(project, end) if end is not None else None
    refs = [a] + ([b] if b else [])
    options = ['diff', '--no-ext-diff', '--no-textconv', '--no-renames', '--ignore-submodules=none', '--no-relative', '-z']
    stats = {}
    for rec in records(git(project, *options, '--numstat', *refs, '--')):
        added, deleted, path = rec.split(b'\t', 2)
        if path in stats:
            raise ValueError('Duplicate Git path')
        stats[path] = (None, None) if (added, deleted)==(b'-', b'-') else (int(added), int(deleted))
    status = records(git(project, *options, '--name-status', *refs, '--'))
    if len(status) % 2:
        raise ValueError('Incomplete Git status')
    kinds = {path: kind for kind, path in zip(status[::2], status[1::2])}
    if set(kinds) != set(stats) or len(kinds)*2 != len(status):
        raise ValueError('Git diff changed during report; rerun on a stable checkout')
    unknown = {b'U', b'X', b'B'}
    if any(k[:1] in unknown for k in kinds.values()):
        raise ValueError('Unmerged or unknown diff status; resolve or use commit comparison')
    untracked = records(git(project, 'ls-files', '--others', '--exclude-standard', '-z', '--')) if b is None else []
    # A staged deletion may leave an untracked replacement at the same path; report separately.
    added = sum(x for x,y in stats.values() if x is not None)
    deleted = sum(y for x,y in stats.values() if y is not None)
    return {'base_commit': a, 'end_commit': b, 'comparison': 'commits' if b else 'working_tree',
            'tracked_changed_paths': len(stats), 'tracked_added_paths': sum(k==b'A' for k in kinds.values()),
            'tracked_deleted_paths': sum(k==b'D' for k in kinds.values()),
            'tracked_other_changed_paths': sum(k not in (b'A', b'D') for k in kinds.values()),
            'tracked_text_lines_added': added, 'tracked_text_lines_deleted': deleted, 'tracked_text_net_lines': added-deleted,
            'binary_paths_without_line_counts': sum(x is None for x,y in stats.values()),
            'tracked_manifest_path_hints': sum(manifest(p) for p in stats),
            'untracked_paths': len(untracked), 'untracked_manifest_path_hints': sum(manifest(p) for p in untracked),
            'untracked_contents_measured': False, 'complexity_measured': False}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--project', type=Path, required=True)
    p.add_argument('--base', required=True, help='Base commit or ref (prefer immutable SHA)')
    p.add_argument('--end', help='Optional end commit; otherwise report worktree')
    a = p.parse_args()
    try:
        print(json.dumps(report(a.project, a.base, a.end), indent=2))
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        # Avoid dumping repository content or command stderr into model context.
        sys.exit('Growth report unavailable: '+ (str(exc) if isinstance(exc, ValueError) else type(exc).__name__))


if __name__ == '__main__':
    main()
