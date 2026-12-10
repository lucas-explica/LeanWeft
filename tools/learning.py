#!/usr/bin/env python3
"""Opt-in, bounded local learning; no LLM, raw logs, prompts or command storage."""
import argparse
import hashlib
import hmac
import json
import os
from pathlib import Path
import re
import secrets
import shlex
import sqlite3
import subprocess
import sys
import time
from contextlib import contextmanager

MAX_EVENTS = 500
MAX_FACTS = 20
MAX_CONFIRMATIONS = 2
MAX_INPUT = 2 * 1024 * 1024
TAG = re.compile(r'[a-z0-9][a-z0-9-]{0,47}\Z')
TOOLS = {'Bash':'shell','exec_command':'shell','Read':'read','Grep':'search','Glob':'search',
         'Edit':'edit','Write':'edit','MultiEdit':'edit','apply_patch':'edit','Skill':'skill'}


def git(root, *args):
    return subprocess.run(['git','-C',str(root),*args],capture_output=True,timeout=5)


def directory(project, init=False):
    root=Path(project).absolute()
    if not root.is_dir() or root.is_symlink(): raise ValueError('Invalid project')
    root=root.resolve(); d=root/'.leanweft'; db=d/'learning.sqlite3'
    for p in (d,db,d/'learning.sqlite3-journal',d/'learning.sqlite3-wal',d/'learning.sqlite3-shm'):
        if p.is_symlink(): raise ValueError('Unsafe learning path')
    if init:
        if git(root,'check-ignore','--no-index','--','.leanweft/learning.sqlite3').returncode!=0:
            raise ValueError('Protect local learning using manage.py protect-memory first')
        tracked=git(root,'ls-files','--','.leanweft/')
        if tracked.returncode!=0 or tracked.stdout: raise ValueError('Tracked local memory or Git unavailable')
        d.mkdir(mode=0o700,exist_ok=True)
    if not db.exists() and not init: raise ValueError('Learning not enabled')
    if db.exists() and not db.is_file(): raise ValueError('Invalid learning database')
    return db


@contextmanager
def connect(project, init=False):
    db=directory(project,init)
    if init and not db.exists():
        fd=os.open(db,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600);os.close(fd)
    con=sqlite3.connect(db,timeout=3)
    try:
        if init:
            con.executescript('''CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY,value TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS events (id INTEGER PRIMARY KEY, session TEXT, tool TEXT, signature TEXT, outcome TEXT, duration INTEGER);
            CREATE TABLE IF NOT EXISTS facts (tag TEXT PRIMARY KEY, instruction TEXT, evidence TEXT, updated INTEGER);
            CREATE TABLE IF NOT EXISTS usage (id INTEGER PRIMARY KEY, kind TEXT, name TEXT, outcome TEXT, tokens INTEGER);''')
            con.execute('INSERT OR IGNORE INTO settings VALUES (?,?)',('key',secrets.token_hex(32)))
        yield con
        con.commit()
    finally:con.close()


def observe(project,payload):
    event=payload.get('hook_event_name'); tool=TOOLS.get(payload.get('tool_name'))
    if event not in ('PostToolUse','PostToolUseFailure') or not tool:return False
    session=payload.get('session_id'); data=payload.get('tool_input')
    if not isinstance(session,str) or not session or not isinstance(data,dict):return False
    # Response text is never read or persisted. Only documented explicit status fields.
    response=payload.get('tool_response'); code=response.get('exit_code') if isinstance(response,dict) else None
    outcome='failure' if event=='PostToolUseFailure' or (type(code) is int and code!=0) else 'success' if type(code) is int and code==0 else 'unknown'
    duration=payload.get('duration_ms'); duration=duration if type(duration) is int and 0<=duration<=86400000 else None
    with connect(project) as c:
        key=bytes.fromhex(c.execute("SELECT value FROM settings WHERE key='key'").fetchone()[0])
        digest=lambda x:hmac.new(key,x.encode('utf-8'),hashlib.sha256).hexdigest()
        # Keyed hashes allow recurrence detection without recording command/path content.
        value=json.dumps(data,sort_keys=True,ensure_ascii=True,separators=(',',':'))
        c.execute('INSERT INTO events(session,tool,signature,outcome,duration) VALUES(?,?,?,?,?)',(digest(session),tool,digest(value),outcome,duration))
        c.execute('DELETE FROM events WHERE id NOT IN (SELECT id FROM events ORDER BY id DESC LIMIT ?)',(MAX_EVENTS,))
    return True


def report(project):
    with connect(project) as c:
        totals=c.execute('SELECT tool,outcome,count(*) FROM events GROUP BY tool,outcome ORDER BY tool,outcome').fetchall()
        repeated=c.execute('SELECT tool,count(*),count(DISTINCT session),sum(outcome=\'failure\') FROM events GROUP BY tool,signature HAVING count(*)>=3 OR (count(DISTINCT session)>=2 AND sum(outcome=\'failure\')>=2) ORDER BY count(*) DESC LIMIT 5').fetchall()
        usage=c.execute('SELECT kind,name,outcome,count(*),sum(tokens),count(tokens) FROM usage GROUP BY kind,name,outcome ORDER BY count(*) DESC LIMIT 10').fetchall()
        return {'events':[dict(tool=t,outcome=o,count=n) for t,o,n in totals], 'recurrence_candidates':[dict(tool=t,calls=n,sessions=s,failures=f) for t,n,s,f in repeated], 'reported_usage':[dict(kind=k,name=n,outcome=o,count=c,tokens=t,measured_count=m) for k,n,o,c,t,m in usage], 'facts':c.execute('SELECT count(*) FROM facts').fetchone()[0], 'note':'Candidates, not causal proof. Unknown outcomes are not successes. No automatic reflection or mutation.'}


def valid_text(s,limit):
    return isinstance(s,str) and 0<len(s)<=limit and all(c.isprintable() for c in s) and not re.search(r'(?i)(password|api[_ -]?key|secret|bearer\s|token\s*[:=]|-----BEGIN)',s)


def fact_schema(c):
    # Lazy migration: old databases remain readable without a new hook or startup scan.
    c.execute("CREATE TABLE IF NOT EXISTS fact_confirmations (tag TEXT, fingerprint TEXT, evidence TEXT, PRIMARY KEY(tag,evidence))")
    c.execute("DELETE FROM fact_confirmations WHERE tag NOT IN (SELECT tag FROM facts)")


def fingerprint(instruction,evidence,updated):
    return hashlib.sha256(json.dumps([instruction,evidence,updated],ensure_ascii=True).encode()).hexdigest()


def confirmations(c,tag,instruction,evidence,updated):
    if not c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='fact_confirmations'").fetchone():return 0
    return min(MAX_CONFIRMATIONS,c.execute('SELECT count(*) FROM fact_confirmations WHERE tag=? AND fingerprint=? AND evidence<>?',(tag,fingerprint(instruction,evidence,updated),evidence)).fetchone()[0])


def remember(project,tag,instruction,evidence):
    if not TAG.fullmatch(tag) or not valid_text(instruction,240) or not valid_text(evidence,160): raise ValueError('Invalid or potentially sensitive fact; use short verified text')
    with connect(project) as c:
        c.execute('BEGIN IMMEDIATE')
        existing=c.execute('SELECT instruction,evidence FROM facts WHERE tag=?',(tag,)).fetchone()
        if not existing and c.execute('SELECT count(*) FROM facts').fetchone()[0]>=MAX_FACTS:raise ValueError('Fact budget reached; consolidate or forget first')
        if existing==(instruction,evidence):return
        fact_schema(c)
        c.execute('DELETE FROM fact_confirmations WHERE tag=?',(tag,))
        c.execute('INSERT OR REPLACE INTO facts VALUES(?,?,?,?)',(tag,instruction,evidence,int(time.time())))


def assess(project,tag,outcome,evidence):
    """Caller-reviewed independent evidence; no automatic trust or permission changes."""
    if not TAG.fullmatch(tag) or outcome not in ('confirm','contradict') or not valid_text(evidence,160):raise ValueError('Invalid evidence')
    with connect(project) as c:
        c.execute('BEGIN IMMEDIATE')
        fact=c.execute('SELECT instruction,evidence,updated FROM facts WHERE tag=?',(tag,)).fetchone()
        if fact is None:raise ValueError('Unknown fact')
        instruction,original,updated=fact
        fact_schema(c)
        if outcome=='contradict':
            # Retire instead of retaining an unsafe fact that an older client could recall.
            c.execute('DELETE FROM fact_confirmations WHERE tag=?',(tag,))
            c.execute('DELETE FROM facts WHERE tag=?',(tag,))
            return {'tag':tag,'status':'retired','authorization_proven':False}
        fp=fingerprint(*fact)
        c.execute('DELETE FROM fact_confirmations WHERE tag=? AND fingerprint<>?',(tag,fp))
        if evidence!=original and confirmations(c,tag,*fact)<MAX_CONFIRMATIONS:
            c.execute('INSERT OR IGNORE INTO fact_confirmations VALUES(?,?,?)',(tag,fp,evidence))
        return {'tag':tag,'reviewed_evidence_count':1+confirmations(c,tag,*fact),'authorization_proven':False}


def forget(project,tag):
    if not TAG.fullmatch(tag):raise ValueError('Invalid tag')
    with connect(project) as c:
        c.execute('BEGIN IMMEDIATE')
        fact_schema(c)
        c.execute('DELETE FROM fact_confirmations WHERE tag=?',(tag,))
        c.execute('DELETE FROM facts WHERE tag=?',(tag,))


def recall(project,tags):
    if not 1<=len(tags)<=3 or not all(TAG.fullmatch(t) for t in tags):raise ValueError('Select one to three exact tags')
    with connect(project) as c:
        return [dict(tag=t,instruction=i,evidence=e,updated=u,reviewed_evidence_count=1+confirmations(c,t,i,e,u)) for t,i,e,u in c.execute('SELECT tag,instruction,evidence,updated FROM facts WHERE tag IN ('+','.join('?' for _ in tags)+')',tags)]


def usage(project,kind,name,outcome,tokens):
    if kind not in ('skill','tool','library') or not TAG.fullmatch(name) or outcome not in ('success','failure','unknown') or (tokens is not None and (type(tokens) is not int or tokens<0 or tokens>100000000)):raise ValueError('Invalid usage observation')
    with connect(project) as c:
        c.execute('INSERT INTO usage(kind,name,outcome,tokens) VALUES(?,?,?,?)',(kind,name,outcome,tokens));c.execute('DELETE FROM usage WHERE id NOT IN (SELECT id FROM usage ORDER BY id DESC LIMIT ?)',(MAX_EVENTS,))


def fragment(project,target):
    directory(project)
    argv=[sys.executable,str(Path(__file__).resolve()),'--project',str(Path(project).resolve()),'observe']
    command=subprocess.list2cmdline(argv) if os.name=='nt' else shlex.join(argv)
    handler={'type':'command','command':command,'timeout':5}
    hooks={'PostToolUse':[{'hooks':[handler]}]}
    if target=='claude':hooks['PostToolUseFailure']=[{'hooks':[handler]}]
    return {'hooks':hooks}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--project',type=Path,required=True);s=p.add_subparsers(dest='action',required=True)
    s.add_parser('init');s.add_parser('observe');s.add_parser('report');s.add_parser('tags')
    f=s.add_parser('fragment');f.add_argument('--target',choices=('claude','codex'),required=True)
    r=s.add_parser('remember');r.add_argument('tag');r.add_argument('instruction');r.add_argument('evidence');r.add_argument('--apply',action='store_true',required=True)
    r=s.add_parser('recall');r.add_argument('tags',nargs='+')
    r=s.add_parser('assess');r.add_argument('tag');r.add_argument('outcome',choices=('confirm','contradict'));r.add_argument('evidence');r.add_argument('--apply',action='store_true',required=True)
    r=s.add_parser('forget');r.add_argument('tag');r.add_argument('--apply',action='store_true',required=True)
    r=s.add_parser('usage');r.add_argument('kind',choices=('skill','tool','library'));r.add_argument('name');r.add_argument('outcome',choices=('success','failure','unknown'));r.add_argument('--tokens',type=int)
    a=p.parse_args();out=None
    if a.action=='init':
        with connect(a.project,True):pass
        out={'enabled':True,'note':'Review and merge hook fragment separately.'}
    elif a.action=='observe':
        raw=sys.stdin.buffer.read(MAX_INPUT+1)
        if len(raw)<=MAX_INPUT:
            d=json.loads(raw)
            if isinstance(d,dict):observe(a.project,d)
    elif a.action=='report':out=report(a.project)
    elif a.action=='fragment':out=fragment(a.project,a.target)
    elif a.action=='remember':remember(a.project,a.tag,a.instruction,a.evidence)
    elif a.action=='recall':out=recall(a.project,a.tags)
    elif a.action=='assess':out=assess(a.project,a.tag,a.outcome,a.evidence)
    elif a.action=='forget':forget(a.project,a.tag)
    elif a.action=='usage':usage(a.project,a.kind,a.name,a.outcome,a.tokens)
    elif a.action=='tags':
        with connect(a.project) as c:out=[x[0] for x in c.execute('SELECT tag FROM facts ORDER BY tag')]
    if out is not None:print(json.dumps(out,ensure_ascii=True))

if __name__=='__main__':
    try:main()
    except (ValueError,OSError,sqlite3.Error,subprocess.SubprocessError,TypeError,RecursionError):sys.exit('LeanWeft learning unavailable or invalid; no inference.')
