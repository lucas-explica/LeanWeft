#!/usr/bin/env python3
"""Delegate external skill activation to a reviewed, installed Vercel Skills CLI."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
from skill_review import snapshot


def prepare(source,project,target,expected,cli,version,apply=False):
    if source.is_symlink() or project.is_symlink() or not project.is_dir():raise ValueError('Unsafe source/project')
    source=source.resolve();project=project.resolve()
    if source.is_relative_to(project):raise ValueError('Stage outside the target project and agent discovery paths')
    name,files,manifest,sha=snapshot(source)
    if sha!=expected:raise ValueError('Reviewed snapshot digest does not match')
    if target not in ('claude','codex') or not version or len(version)>80:raise ValueError('Invalid target or CLI version')
    if not cli:raise ValueError('Supply reviewed installed Vercel skills executable; no automatic download')
    exe=Path(cli).absolute()
    if not exe.is_file():raise ValueError('CLI executable not found')
    for base in ('.agents','.claude'):
        for p in (project/base,project/base/'skills',project/base/'skills'/name):
            if p.is_symlink() or (p.exists() and not p.is_dir()):raise ValueError('Unsafe target: '+str(p))
        if (project/base/'skills'/name).exists():raise ValueError('Existing skill; review ownership and remove/update with Vercel separately')
    for p in (project/'skills-lock.json',project/'skills.config.yaml',project/'skills.config.yml',project/'.gitignore'):
        if p.is_symlink() or (p.exists() and not p.is_file()):raise ValueError('Unsafe configuration path')
    lock=project/'skills-lock.json'
    if lock.exists():
        if lock.stat().st_size>2*1024*1024:raise ValueError('Oversized lockfile')
        state=json.loads(lock.read_text(encoding='utf-8'))
        if not isinstance(state,dict) or not isinstance(state.get('skills'),dict):raise ValueError('Unrecognized lockfile; review manually')
        if name in state['skills']:raise ValueError('Existing lock entry; review with Vercel separately')
    agent='claude-code' if target=='claude' else 'codex'
    # Local source path stays stable for any local-source lock entry. Never use a remote mutable branch here.
    command=[str(exe),'add',str(source),'--skill',name,'--agent',agent,'--copy','--no-gitignore','--yes']
    result={'name':name,'sha256':sha,'cli_version':version,'command':command,'applied':False,'files':manifest,'warning':'Close/reload agent only after verification. CLI config, executable, license, provenance and exact activation policy require review; local source must be retained. No sandbox is created.'}
    if not apply:return result
    actual=subprocess.run([str(exe),'--version'],cwd=project,capture_output=True,text=True,timeout=20,check=True).stdout.strip()
    if actual!=version:raise ValueError('CLI version mismatch')
    if snapshot(source)[3]!=sha:raise ValueError('Source changed before activation')
    # Never print potentially sensitive CLI output into model context. User can run equivalent reviewed command manually.
    subprocess.run(command,cwd=project,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=120,check=True)
    if snapshot(source)[3]!=sha:raise ValueError('Source changed during activation; do not reload agent; inspect installation')
    expected_dest=project/('.claude' if target=='claude' else '.agents')/'skills'/name
    for dest in {expected_dest,project/'.agents/skills'/name}:
        if dest==expected_dest or dest.exists() or dest.is_symlink():
            if dest.is_symlink() or snapshot(dest)[3]!=sha:raise ValueError('Installed bytes differ; do not reload agent; inspect/remove with CLI')
    result.update(applied=True,verified_installed_bytes=True,lockfile_present=lock.is_file())
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('--project',type=Path,required=True);p.add_argument('--target',choices=('claude','codex'),required=True);p.add_argument('--sha256',required=True);p.add_argument('--cli',default=shutil.which('skills'));p.add_argument('--version',required=True,help='Exact output of reviewed skills --version');p.add_argument('--apply',action='store_true');a=p.parse_args();print(json.dumps(prepare(a.source,a.project,a.target,a.sha256,a.cli,a.version,a.apply)))

if __name__=='__main__':
    try:main()
    except (ValueError,OSError,subprocess.SubprocessError,TypeError,RecursionError):sys.exit('Vercel skill operation refused or failed; inspect source, CLI version and project before reloading. No automatic rollback.')
