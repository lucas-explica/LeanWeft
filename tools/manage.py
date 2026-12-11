#!/usr/bin/env python3
"""Optional project-local lifecycle manager. Preview by default, no network."""
import argparse
import base64
import difflib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from install import CORE, ROOT, atomic_new, check_shared_owner, digest, runtime_entries, safe

MAX_FILE = 2 * 1024 * 1024
SHA = re.compile(r'[0-9a-f]{64}')
REV = re.compile(r'[0-9a-f]{40}|[0-9a-f]{64}')
UPSTREAM = 'https://github.com/lucas-explica/LeanWeft'


def require(ok, message):
    if not ok:
        raise ValueError(message)


def managed_path(name, target):
    if target == 'antigravity':
        return isinstance(name, str) and (name == 'AGENTS.md' or bool(re.fullmatch(
            r'\.agents/skills/eh-solve/(?:SKILL\.md|references/[a-zA-Z0-9_.-]+\.(?:md|json))', name)))
    prefix = r'\.claude' if target == 'claude' else r'\.agents'
    skill = prefix + r'/skills/eh-(?!local-|setup(?:/|$))[a-z0-9-]+/(?:SKILL\.md|agents/openai\.yaml|references/[a-zA-Z0-9_.-]+\.(?:md|json))'
    agent = r'\.claude/agents/eh-(?!local-)[a-z0-9-]+\.md' if target == 'claude' else r'\.codex/agents/eh-(?!local-)[a-z0-9-]+\.toml'
    rule = '.claude/rules/eh-runtime.md' if target == 'claude' else 'AGENTS.md'
    return isinstance(name, str) and (name == rule or bool(re.fullmatch(skill, name) or re.fullmatch(agent, name)))


def read(root, name):
    p = Path(name)
    require(safe(root,p), f'Unsafe path: {name}')
    f = root/p
    if not f.exists(): return None
    require(f.is_file(), f'Not a regular file: {name}')
    with f.open('rb') as stream: data = stream.read(MAX_FILE+1)
    require(len(data) <= MAX_FILE, f'File too large: {name}')
    return data


def fingerprint(data): return digest(data) if data is not None else None


def encode(data): return base64.b64encode(data).decode('ascii') if data is not None else None


def decode(data):
    if data is None: return None
    require(isinstance(data,str), 'Invalid stored bytes')
    result = base64.b64decode(data, validate=True)
    require(len(result) <= MAX_FILE, 'Stored bytes too large')
    return result


def serialize(value): return (json.dumps(value, sort_keys=True, indent=2)+'\n').encode()


def manifest_path(target): return f'.leanweft/managed-{target}.json'


def journal_path(target): return f'.leanweft/transaction-{target}.json'


def validate_manifest(m,target):
    require(isinstance(m,dict) and m.get('schema')==1 and m.get('target')==target and isinstance(m.get('version'),str), 'Invalid manifest')
    require(isinstance(m.get('skills'),list) and all(isinstance(x,str) and re.fullmatch('[a-z0-9-]+',x) for x in m['skills']) and type(m.get('agents')) is bool, 'Invalid selection')
    if 'selection' in m:
        selected = m['selection']
        require(isinstance(selected,list) and bool(selected) and all(isinstance(x,str) and re.fullmatch('[a-z0-9-]+',x) for x in selected) and len(selected)==len(set(selected)), 'Invalid profile selection')
        profiles = set(selected) & {'core','lean','all'}
        require(len(profiles)<=1 and (not profiles or profiles=={'core'} or len(selected)==1), 'Invalid profile selection')
        explicit = set(selected)-profiles
        require(explicit <= set(m['skills']) and (bool(profiles) or explicit==set(m['skills'])), 'Selection does not match managed skills')
    require(isinstance(m.get('files'),dict) and all(managed_path(k,target) and isinstance(v,str) and SHA.fullmatch(v) for k,v in m['files'].items()), 'Invalid ownership paths or hashes')
    if 'source' in m:
        src=m['source']
        require(isinstance(src,dict) and set(src)=={'upstream','revision'} and src['upstream']==UPSTREAM and
                (src['revision'] is None or isinstance(src['revision'],str) and REV.fullmatch(src['revision'])), 'Invalid source metadata')
    return m


def load_manifest(root,target):
    raw=read(root,manifest_path(target))
    return validate_manifest(parse_json(raw),target) if raw is not None else None


def parse_json(raw):
    def pairs(items):
        result={}
        for key,value in items:
            require(key not in result, 'Duplicate JSON property')
            result[key]=value
        return result
    return json.loads(raw, object_pairs_hook=pairs)


def current_state(root,m):
    return {k:read(root,k) for k in m['files']}


def verify_owned(root,m):
    state=current_state(root,m)
    require(all(fingerprint(state[k])==v for k,v in m['files'].items()), 'Managed files missing or modified; preserve them and review manually')
    return state


def replace(root,name,expected,new):
    require(read(root,name)==expected, f'Changed during operation: {name}')
    if expected==new: return
    p=root/name
    if new is None: p.unlink(); return
    if expected is None: atomic_new(p,new); return
    fd,temp=tempfile.mkstemp(prefix='.lw-manage-',dir=p.parent)
    try:
        with os.fdopen(fd,'wb') as f:
            f.write(new); f.flush(); os.fsync(f.fileno())
        require(read(root,name)==expected, f'Changed during operation: {name}')
        os.chmod(temp,stat.S_IMODE(p.stat().st_mode))
        os.replace(temp,p)
    finally:
        if os.path.exists(temp): os.unlink(temp)


def recover(root,target,apply=False):
    jpath=journal_path(target); raw=read(root,jpath)
    require(raw is not None, 'No pending transaction')
    j=json.loads(raw)
    require(j.get('target')==target and isinstance(j.get('changes'),dict), 'Invalid transaction')
    before={}; after={}
    for k,v in j['changes'].items():
        require(k==manifest_path(target) or managed_path(k,target), 'Invalid transaction path')
        require(isinstance(v,dict) and set(v)=={'before','after'}, 'Invalid transaction state')
        before[k]=decode(v['before']); after[k]=decode(v['after'])
        require(read(root,k) in (before[k],after[k]), f'Unexpected content; manual recovery needed: {k}')
    if apply:
        for k in reversed(list(before)):
            replace(root,k,read(root,k),before[k])
        replace(root,jpath,raw,None)
    return {'operation':'recover','applied':apply,'paths':list(before)}


def transaction(root,target,before,after,apply):
    changes={k:{'before':encode(before[k]),'after':encode(after[k])} for k in before if before[k]!=after[k]}
    plan={k:('add' if before[k] is None else 'remove' if after[k] is None else 'replace') for k in changes}
    if not apply or not changes: return plan
    jpath=journal_path(target); record=serialize({'target':target,'changes':changes})
    require(len(record)<=MAX_FILE,'Transaction too large')
    require(all(read(root,k)==before[k] for k in changes),'Files changed after planning')
    atomic_new(root/jpath,record) # exclusive journal: concurrent managed mutations refuse
    try:
        for k in changes: replace(root,k,before[k],after[k])
        replace(root,jpath,record,None)
    except Exception:
        # Leave journal for explicit recovery; never overwrite unexpected content.
        raise
    return plan


def source_info(source):
    """Record a clean official checkout HEAD if observable; hashes, not origin, own files."""
    result={'upstream':UPSTREAM,'revision':None}
    if not (source/'.git').exists() or not shutil.which('git'): return result
    def git(*args):
        return subprocess.run(['git','--no-optional-locks','-c','core.fsmonitor=false','-C',str(source),*args],
                              capture_output=True,timeout=10,check=True).stdout.decode().strip()
    try:
        if Path(git('rev-parse','--show-toplevel')).resolve()!=source.resolve(): return result
        origin=git('config','--local','--get','remote.origin.url').rstrip('/')
        if origin.endswith('.git'): origin=origin[:-4]
        if origin.lower() not in (UPSTREAM.lower(),'git@github.com:lucas-explica/leanweft','ssh://git@github.com/lucas-explica/leanweft'): return result
        revision=git('rev-parse','HEAD')
        # Include ignored runtime inputs: an ignored extra reference could be installed.
        changed=git('status','--porcelain','--untracked-files=all','--ignored=matching','--','runtime','VERSION','install.py','tools/manage.py')
        if not changed and REV.fullmatch(revision) and git('rev-parse','HEAD')==revision:
            result['revision']=revision
    except (OSError,UnicodeError,subprocess.SubprocessError): pass
    return result


def selection_info(m, previous=None):
    if m is None:
        return {}
    info = {'selection':m.get('selection'), 'skills':m['skills']}
    if 'selection' not in m and m['target'] != 'antigravity':
        # Older receipts record only the resolved set; never guess the user's intent.
        info['suggested_core_selection'] = ['core', *sorted(set(m['skills'])-set(CORE))]
        info['missing_core_skills'] = sorted(set(CORE)-set(m['skills']))
    if previous is not None:
        info['added_skills'] = sorted(set(m['skills'])-set(previous['skills']))
        info['removed_skills'] = sorted(set(previous['skills'])-set(m['skills']))
    return info


def bundle(target,selection,agents,source=ROOT):
    selection = sorted(set(selection))
    entries={k.as_posix():v for k,v in runtime_entries(target,selection,agents,source).items()}
    require(all(managed_path(k,target) for k in entries),'Unexpected source layout')
    actual=sorted({Path(k).parts[2][3:] for k in entries if '/skills/' in k and k.endswith('/SKILL.md')})
    manifest={'schema':1,'target':target,'version':(source/'VERSION').read_text().strip(), 'skills':actual,'selection':selection,'agents':agents,'source':source_info(source),'files':{k:digest(v) for k,v in entries.items()}}
    return validate_manifest(manifest,target),entries


def operate(root,target,operation,selection=None,agents=None,previous=None,apply=False,protect_local_flag=False):
    require(root.is_dir() and not root.is_symlink(),'Existing non-symlink project required')
    root=root.resolve(); mp=manifest_path(target)
    if operation=='recover':
        check_shared_owner(root,target)
        return recover(root,target,apply)
    if operation=='protect-memory': return protect_memory(root,apply)
    require(read(root,journal_path(target)) is None,'Pending transaction; use recover after confirming no active writer')
    if operation=='monitor': return monitor(root,target,apply,protect_local_flag)
    if operation not in ('status','doctor'):
        check_shared_owner(root,target)
    m=load_manifest(root,target)
    if operation in ('status','doctor'):
        states={k:('ok' if fingerprint(v)==m['files'][k] else 'missing' if v is None else 'modified') for k,v in current_state(root,m).items()} if m else {}
        result={'managed':m is not None,'version':m['version'] if m else None,'files':states,'rollback_available':bool(m and m.get('previous'))}
        result.update(selection_info(m))
        if m and 'source' in m: result['source']=m['source']
        if operation=='doctor':
            result['client_on_path']=bool(shutil.which({'claude':'claude','codex':'codex','antigravity':'agy'}[target]))
            result['git_on_path']=bool(shutil.which('git'))
            result['memory_ignored']=None
            if result['git_on_path']:
                p=subprocess.run(['git','-C',str(root),'check-ignore','--no-index','--','.leanweft/STATE.md'],capture_output=True,timeout=10)
                if p.returncode in (0,1): result['memory_ignored']=p.returncode==0
            if result['git_on_path']:
                tracked=subprocess.run(['git','-C',str(root),'ls-files','--','.leanweft/'],capture_output=True,timeout=10)
                result['tracked_memory_files']=len(tracked.stdout.splitlines()) if tracked.returncode==0 else None
            result['native_behavior_verified']=False
        return result
    if operation in ('install','adopt'):
        require(m is None,'Already managed; use upgrade')
        source=previous if operation=='adopt' else ROOT
        require(source is not None and source.is_dir(),'Trusted previous toolkit required for adoption')
        new,entries=bundle(target,selection or (['core'] if operation=='install' and target!='antigravity' else ['lean']),bool(agents),source)
        before={k:read(root,k) for k in entries}
        if operation=='adopt':
            # Adoption proves ownership, not a preference for future profile expansion.
            new.pop('selection')
            require(all(before[k]==v for k,v in entries.items()),'Adoption requires exact prior-release files; no modified or missing files accepted')
        else:
            require(all(v is None for v in before.values()),'Existing files are not owned; use explicit exact adoption or manual review')
        after=entries.copy()
    else:
        require(m is not None,'No managed installation')
        before=verify_owned(root,m)
        if operation in ('upgrade','diff'):
            requested = selection or m.get('selection',m['skills'])
            new,entries=bundle(target,requested,m['agents'] if agents is None else agents)
            if selection is None and 'selection' not in m:
                new.pop('selection')  # keep legacy receipts exact until an explicit choice
            # Retain one previous state only; no recursive history or arbitrary file backups.
            new['previous']={'manifest':{k:v for k,v in m.items() if k!='previous'},'contents':{k:encode(v) for k,v in before.items()}}
            if all(new.get(k)==m.get(k) for k in ('files','version','skills','selection','agents','source')):
                result = {'operation':operation,'applied':False,'changes':{}, **selection_info(new,m)}
                if operation=='diff': result['diffs']={}
                return result
            after={k:entries.get(k) for k in before.keys()|entries.keys()}
        elif operation=='rollback':
            prev=m.get('previous'); require(isinstance(prev,dict),'No rollback available')
            new=validate_manifest(prev['manifest'],target)
            require('previous' not in new and set(prev['contents'])==set(new['files']),'Invalid rollback data')
            entries={k:decode(v) for k,v in prev['contents'].items()}
            require(all(fingerprint(entries[k])==v for k,v in new['files'].items()),'Invalid rollback hashes')
            after={k:entries.get(k) for k in before.keys()|entries.keys()}
        elif operation=='uninstall': new=None; after={k:None for k in before}
        else: raise ValueError('Unknown operation')
        for k in after.keys()-before.keys():
            require(read(root,k) is None,f'Unowned conflict: {k}')
            before[k]=None
    # Stable order, manifest last; preserve unrelated config and memory.
    before=dict(sorted(before.items())); after=dict(sorted(after.items()))
    before[mp]=read(root,mp); after[mp]=serialize(new) if new is not None else None
    info = selection_info(new,m)
    if operation=='diff':
        require(not apply,'diff is read-only')
        return {'operation':'diff','applied':False,'changes':transaction(root,target,before,after,False), **info,
                'diffs':{k:list(difflib.unified_diff((before[k] or b'').decode('utf-8').splitlines(),(after[k] or b'').decode('utf-8').splitlines(),fromfile=k+' (installed)',tofile=k+' (candidate)',lineterm='')) for k in before if k!=mp and before[k]!=after[k]}}
    plan=transaction(root,target,before,after,apply)
    return {'operation':operation,'applied':apply,'changes':plan, **info}


def protect_memory(root,apply):
    """Only standard project-local Git exclude; never touch tracked files or global rules."""
    require(shutil.which('git') is not None,'Git required')
    require(safe(root,Path('.git/info/exclude')) and (root/'.git').is_dir(),'Standard local Git directory required; worktrees need manual review')
    g=['git','-C',str(root)]
    check=subprocess.run([*g,'ls-files','--','.leanweft/'],capture_output=True,timeout=10,check=True)
    require(not check.stdout,'Memory is already tracked; review separately, no automatic untracking')
    ignored=subprocess.run([*g,'check-ignore','--no-index','--','.leanweft/STATE.md'],capture_output=True,timeout=10)
    require(ignored.returncode in (0,1),'Cannot verify Git exclude')
    if ignored.returncode==0:return {'operation':'protect-memory','applied':False,'already_ignored':True}
    name='.git/info/exclude';old=read(root,name);base=old or b''
    new=base+(b'\n' if base and not base.endswith(b'\n') else b'')+b'/.leanweft/\n'
    if apply:replace(root,name,old,new)
    return {'operation':'protect-memory','applied':apply,'path':name,'rule':'/.leanweft/','already_ignored':False}


def protect_local(root, apply=False):
    """Protect Claude's project-local settings using only .git/info/exclude."""
    require(shutil.which('git') is not None,'Git required')
    git_dir = root/'.git'
    require(git_dir.is_dir() and not git_dir.is_symlink() and safe(root,Path('.git/info/exclude')),
            'Standard local Git directory required; worktrees need manual review')
    name='.claude/settings.local.json'; g=['git','-C',str(root)]
    tracked=subprocess.run([*g,'ls-files','--',name],capture_output=True,timeout=10,check=True)
    require(not tracked.stdout,'Local settings already tracked; review manually')
    ignored=subprocess.run([*g,'check-ignore','--no-index','--',name],capture_output=True,timeout=10)
    require(ignored.returncode in (0,1),'Cannot verify Git exclude')
    if ignored.returncode==0:
        return {'operation':'protect-local','applied':False,'path':'.git/info/exclude','rule':'/.claude/settings.local.json','already_ignored':True}
    exclude='.git/info/exclude'; old=read(root,exclude); base=old or b''
    rule=b'/.claude/settings.local.json\n'
    new=base+(b'\n' if base and not base.endswith(b'\n') else b'')+rule
    if apply: replace(root,exclude,old,new)
    return {'operation':'protect-local','applied':apply,'path':exclude,'rule':'/.claude/settings.local.json','already_ignored':False}


def _legacy_statusline(value, helper):
    if not isinstance(value,dict) or value.get('type')!='command' or set(value)-{'type','command','padding'}: return False
    command=value.get('command'); expected=helper.resolve().as_posix()
    if not isinstance(command,str) or value.get('padding',1)!=1: return False
    # Accept documented interpreter spellings, but only when the final helper is exact.
    return bool(re.fullmatch(r'(?:(?:py -3)|python|python3|"[A-Za-z]:[^"\r\n]+python(?:\.exe)?")\s+"?'+re.escape(expected)+r'"?',command))


def monitor(root, target, apply=False, protect_local_flag=False):
    """Configure only a project-local status line; refuse conflicts."""
    require(target == 'claude', 'Monitoring helper supports Claude Code only')
    name = '.claude/settings.local.json'
    require(shutil.which('git'), 'Git required to verify local settings privacy')
    require(load_manifest(root, target) is not None, 'Managed installation required')
    helper = ROOT / 'tools/claude_statusline.py'
    require(helper.is_file() and not helper.is_symlink(), 'Missing trusted status helper')
    # Reject shell metacharacters rather than interpolate unsafe paths.
    paths = [Path(sys.executable).resolve().as_posix(), helper.resolve().as_posix()]
    require(all(re.fullmatch(r'[A-Za-z0-9_./: ()-]+', x) for x in paths), 'Unsupported command path; configure manually')
    desired = {'type': 'command', 'command': ' '.join('"'+x+'"' for x in paths), 'padding': 1}
    raw = read(root, name)
    settings = parse_json(raw) if raw is not None else {}
    require(isinstance(settings, dict), 'Settings must be a JSON object')
    require('statusLine' not in settings or settings['statusLine'] == desired or _legacy_statusline(settings['statusLine'], helper),
            'Existing statusLine conflict; review manually')
    g = ['git', '-C', str(root)]
    tracked = subprocess.run([*g, 'ls-files', '--', name], capture_output=True, timeout=10, check=True)
    require(not tracked.stdout, 'Local settings already tracked; review manually')
    ignored = subprocess.run([*g, 'check-ignore', '--no-index', '--', name], capture_output=True, timeout=10)
    protection = None
    if ignored.returncode != 0 and protect_local_flag:
        protection = protect_local(root, apply)
        if apply:
            ignored = subprocess.run([*g, 'check-ignore', '--no-index', '--', name], capture_output=True, timeout=10)
        else:
            ignored = None
    if ignored is None:
        ignored_ok = True
    else:
        ignored_ok = ignored.returncode == 0
    require(ignored_ok, 'Local settings not ignored; use --protect-local (preview, then --apply)')
    changed = settings.get('statusLine') != desired
    if apply and changed:
        settings['statusLine'] = desired
        replace(root, name, raw, serialize(settings))
    result={'operation':'monitor', 'applied':apply and changed, 'path':name,
            'statusLine':desired, 'changed':changed, 'native_behavior_verified':False}
    if protection is not None: result['protect_local']=protection
    return result


def summarize(result):
    result = dict(result)
    if 'files' in result:
        files = result.pop('files')
        result['file_counts'] = {s:sum(v == s for v in files.values()) for s in ('ok','missing','modified')}
        result['conflicts'] = {k:v for k,v in files.items() if v != 'ok'}
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('operation',choices=('install','adopt','status','doctor','upgrade','rollback','uninstall','recover','diff','protect-memory','monitor'))
    p.add_argument('--project',type=Path,required=True); p.add_argument('--target',choices=('claude','codex','antigravity'),required=True)
    p.add_argument('--skills',nargs='+'); p.add_argument('--agents',action=argparse.BooleanOptionalAction,default=None)
    p.add_argument('--summary',action='store_true'); p.add_argument('--protect-local',action='store_true'); p.add_argument('--previous',type=Path); p.add_argument('--apply',action='store_true'); a=p.parse_args()
    try:
        result = operate(a.project,a.target,a.operation,a.skills,a.agents,a.previous,a.apply,a.protect_local)
        print(json.dumps(summarize(result) if a.summary else result,indent=2))
    except (OSError,ValueError,KeyError,TypeError,subprocess.SubprocessError) as e: p.exit(2,'Refused: '+str(e)+'\n')

if __name__=='__main__': main()
