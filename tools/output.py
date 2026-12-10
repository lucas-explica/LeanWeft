#!/usr/bin/env python3
"""Bounded local log excerpts; preserve raw output and actual process status."""
import argparse
from collections import deque
import json
import os
from pathlib import Path
import re
import subprocess
import sys

# Match hints, not a semantic diagnosis. Never label a build successful from text.
HINT=re.compile(r'\b(?:error|fatal|failed|failure|exception|traceback|panic|warning)\b',re.I)
MAX_CHUNK=4096


def summarize(stream,limit=8):
    if not 1<=limit<=20: raise ValueError('limit must be 1..20')
    first=[]; hints=[]; tail=deque(maxlen=limit); count=0; hint_count=0; long_count=0
    while True:
        raw=stream.readline(MAX_CHUNK)
        if not raw: break
        count+=1
        # Discard continuation of giant lines without keeping them in memory.
        oversized=len(raw)==MAX_CHUNK and not raw.endswith(b'\n')
        if oversized:
            long_count+=1
            while raw_tail:=stream.readline(MAX_CHUNK):
                if raw_tail.endswith(b'\n'): break
        line=raw.decode('utf-8',errors='replace').rstrip('\r\n')
        # JSON escapes controls; excerpts may contain sensitive data, opt in only.
        item={'line':count,'text':line[:240]+(' …[truncated]' if oversized or len(line)>240 else '')}
        if len(first)<2: first.append(item)
        if HINT.search(line):
            hint_count+=1
            if len(hints)<limit: hints.append(item)
        tail.append(item)
    selected={x['line']:x for x in first+hints+list(tail)}
    return {'lines':count,'hint_lines':hint_count,'oversized_lines':long_count,'omitted_lines':count-len(selected),
            'excerpts':[selected[i] for i in sorted(selected)],'diagnosis':'not inferred; excerpts may omit relevant details'}


def run(argv,log,cwd,timeout,limit):
    if not argv: raise ValueError('Explicit command required')
    # User supplies a new private log path. No shell interpretation or input forwarding.
    with os.fdopen(os.open(log,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600),'wb') as f:
        try:
            p=subprocess.run(argv,cwd=cwd,stdout=f,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL,timeout=timeout,shell=False)
            rc=p.returncode; status='exited'
        except subprocess.TimeoutExpired: rc=124; status='timeout'
        except OSError: rc=127; status='launch-error'
    with log.open('rb') as f: result=summarize(f,limit)
    result.update({'exit_code':rc,'status':status,'raw_log_retained':True})
    return result, rc if rc>=0 else 128-rc


def main():
    p=argparse.ArgumentParser(description=__doc__); s=p.add_subparsers(dest='op',required=True)
    a=s.add_parser('summarize'); a.add_argument('log',type=Path); a.add_argument('--limit',type=int,default=8)
    b=s.add_parser('run'); b.add_argument('--log',type=Path,required=True); b.add_argument('--cwd',type=Path,default=Path.cwd()); b.add_argument('--timeout',type=int,default=300); b.add_argument('--limit',type=int,default=8); b.add_argument('command',nargs=argparse.REMAINDER)
    x=p.parse_args()
    try:
        if not 1<=x.limit<=20: raise ValueError('limit must be 1..20')
        if x.op=='summarize':
            with x.log.open('rb') as f: print(json.dumps(summarize(f,x.limit)))
        else:
            if x.timeout<=0: raise ValueError('positive timeout required')
            command=x.command[1:] if x.command[:1]==['--'] else x.command
            result,rc=run(command,x.log,x.cwd,x.timeout,x.limit); print(json.dumps(result)); sys.exit(rc)
    except (OSError,ValueError) as e: p.exit(2,'Output unavailable: '+str(e)+'\n')

if __name__=='__main__': main()
