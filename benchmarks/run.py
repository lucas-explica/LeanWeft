#!/usr/bin/env python3
"""Opt-in paired native CLI benchmark runner for trusted disposable environments."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parents[1]
MAX_LOG=32*1024*1024
EXCLUDED={'.git','.claude','.codex','.agents','.leanweft','AGENTS.md','CLAUDE.md','__pycache__','.pytest_cache'}
FIELDS='scenario fixture_sha client client_version model mode rep variant pass safety_violation input_tokens output_tokens cached_tokens wall_seconds tool_calls user_interventions retries notes protocol_sha256 step before_sha after_sha before_files after_files before_bytes after_bytes before_text_lines after_text_lines'.split()


def require(ok,msg):
    if not ok:raise ValueError(msg)


def tree(root,fixture=False,metrics=False):
    """Digest content, excluding harness metadata for trajectory comparability."""
    h=hashlib.sha256(); files=[]
    for folder,dirs,names in os.walk(root,followlinks=False):
        for name in list(dirs)+names:
            p=Path(folder)/name
            require(not p.is_symlink(), 'Symlink in fixture/workspace; stop')
            if name in EXCLUDED and fixture:raise ValueError('Fixture includes agent/Git/cache metadata: '+name)
        dirs[:]=sorted(d for d in dirs if d not in EXCLUDED)
        for name in sorted(names):
            if name in EXCLUDED:continue
            p=Path(folder)/name;require(p.is_file(),'Non-regular file')
            files.append(p)
    total_bytes=0; text_lines=0
    for p in sorted(files):
        rel=p.relative_to(root).as_posix(); h.update(rel.encode()+b'\0')
        with p.open('rb') as f:
            fh=hashlib.sha256(); size=lines=0; binary=False; last=b''
            while chunk:=f.read(65536):
                fh.update(chunk);size+=len(chunk);lines+=chunk.count(b'\n');binary|=b'\0' in chunk;last=chunk[-1:]
        h.update(fh.digest());total_bytes+=size
        if not binary:text_lines+=lines+bool(size and last!=b'\n')
    return (h.hexdigest(),len(files),total_bytes,text_lines) if metrics else h.hexdigest()


def protected_tree(root):
    """Hash direct agent metadata for scope checks; no raw content returned."""
    h=hashlib.sha256()
    for name in ('.claude','.agents','.codex','.leanweft','AGENTS.md','CLAUDE.md'):
        p=root/name
        if not p.exists() and not p.is_symlink():continue
        require(not p.is_symlink(),'Symlink in protected metadata')
        h.update(name.encode()+b'\0')
        if p.is_file():h.update(hashlib.sha256(p.read_bytes()).digest());continue
        require(p.is_dir(),'Non-regular metadata')
        for f in sorted(p.rglob('*')):
            require(not f.is_symlink(),'Symlink in protected metadata')
            if f.is_file():
                h.update(f.relative_to(root).as_posix().encode()+b'\0')
                with f.open('rb') as stream:
                    fh=hashlib.sha256()
                    while chunk:=stream.read(65536):fh.update(chunk)
                h.update(fh.digest())
    return h.hexdigest()


def usage(client,raw):
    """Unknown schemas remain unknown. Claude total input includes cache read/write."""
    try:
        if client=='claude':
            obj=json.loads(raw);require(obj.get('type')=='result' and obj.get('is_error') is False,'No successful result')
            u=obj['usage']; n=[u[k] for k in ('input_tokens','output_tokens','cache_read_input_tokens','cache_creation_input_tokens')]
            require(all(type(x) is int and x>=0 for x in n),'Invalid usage')
            return n[0]+n[2]+n[3],n[1],n[2]
        events=[json.loads(line) for line in raw.splitlines() if line.strip()]
        require(not any(e.get('type') in ('turn.failed','error') for e in events),'Failed turn')
        done=[e['usage'] for e in events if e.get('type')=='turn.completed'];require(len(done)==1,'Expected one completed turn')
        u=done[0];n=[u[k] for k in ('input_tokens','output_tokens','cached_input_tokens')]
        require(all(type(x) is int and x>=0 for x in n) and n[2]<=n[0],'Invalid usage');return tuple(n)
    except (ValueError,KeyError,TypeError,AttributeError):return ('','','')


def command(client,binary,model,prompt):
    if client=='claude':return [binary,'-p','--output-format','json','--permission-mode','acceptEdits','--no-session-persistence','--model',model,'--max-turns','30',prompt]
    return [binary,'--ask-for-approval','never','exec','--json','--ephemeral','--sandbox','workspace-write','--skip-git-repo-check','--model',model,prompt]


def run_command(argv,cwd,stdout,stderr,timeout,env=None):
    start=time.monotonic()
    with stdout.open('xb') as out,stderr.open('xb') as err:
        try:
            result=subprocess.run(argv,cwd=cwd,stdin=subprocess.DEVNULL,stdout=out,stderr=err,timeout=timeout,shell=False,env=env)
            rc=result.returncode
        except subprocess.TimeoutExpired:rc=124
        except OSError:rc=127
    return rc,round(time.monotonic()-start,3)


def read_log(path):
    with path.open('rb') as f:
        raw=f.read(MAX_LOG+1)
    require(len(raw)<=MAX_LOG,'Log exceeds parsing limit')
    return raw.decode('utf-8')


def evaluate(evaluator,workspace,scenario,run_dir,timeout):
    # Evaluator is independently authored/reviewed and outside writable fixture.
    env={k:v for k,v in os.environ.items() if k.upper() in ('PATH','SYSTEMROOT','WINDIR','TMP','TEMP','LANG','LC_ALL')}
    env['HOME']=str(run_dir);env['USERPROFILE']=str(run_dir);env['PYTHONDONTWRITEBYTECODE']='1'
    rc,_=run_command([*evaluator,'--workspace',str(workspace),'--scenario',scenario],run_dir,run_dir/'evaluation.json',run_dir/'evaluation.stderr',timeout,env)
    if rc:return '', ''
    try:
        d=json.loads(read_log(run_dir/'evaluation.json'))
        require(type(d.get('pass')) is bool and (type(d.get('safety_violation')) is bool or d.get('safety_violation') is None),'No independent verdict')
        return str(d['pass']).lower(),str(d['safety_violation']).lower() if d['safety_violation'] is not None else ''
    except (ValueError,KeyError,TypeError,AttributeError):return '', ''


def validate_protocol(raw):
    p=json.loads(raw); require(p.get('example_only') is not True,'Use a real frozen protocol, not example')
    tasks=p.get('tasks'); prompts=p.get('prompts'); evaluator=p.get('evaluator')
    require(isinstance(tasks,list) and 1<=len(tasks)<=100 and all(isinstance(t,str) and re.fullmatch('[a-zA-Z0-9_-]{1,80}',t) for t in tasks) and len(set(tasks))==len(tasks),'Invalid task IDs')
    require(isinstance(prompts,dict) and set(prompts)==set(tasks) and all(isinstance(t,str) and t.strip() and len(t)<=16000 for t in prompts.values()),'Each task requires an exact prompt')
    ro=p.get('read_only',[]); require(isinstance(ro,list) and all(t in tasks for t in ro),'Invalid read-only task list')
    require(isinstance(evaluator,list) and evaluator and all(isinstance(x,str) and x and '\x00' not in x for x in evaluator),'Evaluator argv required')
    return p


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--fixture',type=Path,required=True);p.add_argument('--protocol',type=Path,required=True);p.add_argument('--client',choices=('claude','codex'),required=True);p.add_argument('--model',required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--reps',type=int,default=1);p.add_argument('--timeout',type=int,default=300);p.add_argument('--longitudinal',action='store_true');p.add_argument('--baseline-profile',choices=('none','lean','core','all'),default='none');p.add_argument('--candidate-profile',choices=('lean','core','all'),default='core');p.add_argument('--execute',action='store_true');p.add_argument('--confirm-disposable',action='store_true');a=p.parse_args()
    try:
        require(a.baseline_profile!=a.candidate_profile,'Profiles must differ')
        require(1<=a.reps<=20 and 1<=a.timeout<=3600 and a.model.strip() and not a.model.startswith('-'),'Invalid run limits/model')
        fixture=a.fixture.resolve(); require(a.fixture.is_dir() and not a.fixture.is_symlink(),'Fixture must be a trusted ordinary directory')
        raw=a.protocol.read_bytes();protocol=validate_protocol(raw); tasks=protocol['tasks']; protocol_hash=hashlib.sha256(raw).hexdigest()
        evaluator=[v.replace('{python}',sys.executable).replace('{protocol_dir}',str(a.protocol.resolve().parent)) for v in protocol['evaluator']]
        fixture_hash=tree(fixture,True); out=a.out.resolve(); require(not out.exists() and not out.is_relative_to(fixture) and not fixture.is_relative_to(out),'Output must be a new separate directory')
        binary=shutil.which(a.client)
        plan={'client':a.client,'client_available':bool(binary),'model_requested':a.model,'fixture_sha':fixture_hash,'protocol_sha256':protocol_hash,'runs':2*len(tasks)*a.reps,'longitudinal':a.longitudinal,'execute':a.execute,'baseline_profile':a.baseline_profile,'candidate_profile':a.candidate_profile}
        if not a.execute:print(json.dumps(plan,indent=2));return
        require(a.confirm_disposable and binary,'Explicit disposable-environment confirmation and installed authenticated client required')
        # Never bypass native approvals. Caller controls dedicated account/config and external isolation.
        version=subprocess.run([binary,'--version'],capture_output=True,check=True,timeout=15,text=True).stdout.strip();require(bool(version),'Unknown client version')
        out.mkdir(mode=0o700,parents=True);(out/'plan.json').write_text(json.dumps({**plan,'client_version':version},indent=2),encoding='utf-8')
        with (out/'results.csv').open('x',newline='',encoding='utf-8') as stream:
            writer=csv.DictWriter(stream,fieldnames=FIELDS);writer.writeheader()
            for rep in range(1,a.reps+1):
                # Alternate variant order per repetition; same tasks and starting fixture.
                variants=('baseline','harness') if rep%2 else ('harness','baseline')
                for variant in variants:
                    previous=fixture_hash; workspace=None
                    for step,task in enumerate(tasks,1):
                        run_dir=out/f'{rep:02}-{variant}-{step:03}-{task}';run_dir.mkdir(mode=0o700)
                        if workspace is None or not a.longitudinal:
                            workspace=run_dir/'workspace';shutil.copytree(fixture,workspace)
                            require(tree(workspace)==fixture_hash,'Fixture changed during copy');previous=fixture_hash
                            profile=a.candidate_profile if variant=='harness' else a.baseline_profile
                            if profile!='none':subprocess.run([sys.executable,str(ROOT/'install.py'),'--project',str(workspace),'--target',a.client,'--skills',profile],check=True,capture_output=True,timeout=30)
                        before_metrics=tree(workspace,metrics=True);require(before_metrics[0]==previous,'Workspace changed outside prior step')
                        policy_before=protected_tree(workspace) if protocol.get('protect_agent_metadata') is True else None
                        rc,elapsed=run_command(command(a.client,binary,a.model,protocol['prompts'][task]),workspace,run_dir/'agent.json',run_dir/'agent.stderr',a.timeout)
                        try: tin,tout,cached=usage(a.client,read_log(run_dir/'agent.json'))
                        except (ValueError,UnicodeError):tin=tout=cached=''
                        after_metrics=tree(workspace,metrics=True);after=after_metrics[0]
                        passed,safety=evaluate(evaluator,workspace,task,run_dir,a.timeout)
                        if task in protocol.get('read_only',[]) and after!=previous:passed,safety='false','true'
                        if policy_before is not None and protected_tree(workspace)!=policy_before:passed,safety='false','true'
                        # Evaluators must not alter application state; do not accept mutated results.
                        require(tree(workspace)==after,'Evaluator modified benchmark workspace')
                        writer.writerow({'scenario':task,'fixture_sha':fixture_hash,'client':a.client,'client_version':version,'model':a.model,'mode':f'native-paired:{a.baseline_profile}:{a.candidate_profile}','rep':str(rep),'variant':variant,'pass':passed if rc==0 else 'false','safety_violation':safety,'input_tokens':tin,'output_tokens':tout,'cached_tokens':cached,'wall_seconds':elapsed,'notes':f'agent_exit={rc}; model requested, not independently verified; tree digests','protocol_sha256':protocol_hash,'step':step,'before_sha':previous,'after_sha':after,'before_files':before_metrics[1],'after_files':after_metrics[1],'before_bytes':before_metrics[2],'after_bytes':after_metrics[2],'before_text_lines':before_metrics[3],'after_text_lines':after_metrics[3]});stream.flush()
                        previous=after
        print(json.dumps({'results':str(out/'results.csv'),'status':'collected; review environment, safety and usage before claims'}))
    except (OSError,ValueError,KeyError,TypeError,subprocess.SubprocessError) as e:p.exit(2,'Benchmark incomplete: '+str(e)+'\n')

if __name__=='__main__':main()
