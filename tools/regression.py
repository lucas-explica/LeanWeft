#!/usr/bin/env python3
"""Individual static-analysis deltas, with explicit unknowns and no source echo."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
from urllib.parse import unquote, urlparse
from evidence_report import load, compare


def identity(*parts): return hashlib.sha256(json.dumps(parts,ensure_ascii=True,sort_keys=True).encode()).hexdigest()


def pathkey(value,root):
    if not isinstance(value,str) or not value or '\x00' in value: return None
    if value.startswith('file:'):
        p=urlparse(value)
        if p.netloc not in ('','localhost') or p.query or p.fragment: return None
        value=unquote(p.path)
        if re.match(r'^/[A-Za-z]:/',value): value=value[1:]
    elif '://' in value: return None
    value=value.replace('\\','/'); root=root.replace('\\','/').rstrip('/')
    if root and (value.startswith(root+'/')): value=value[len(root)+1:]
    p=PurePosixPath(value)
    if p.is_absolute() or '..' in p.parts or re.match(r'^[A-Za-z]:',value) or str(p)=='.': return None
    return p.as_posix()


def findings(tool,data,root=''):
    known=Counter(); unknown=0
    def add(producer,rule,path,line,col,severity,stable=None):
        nonlocal unknown
        path=pathkey(path,root)
        if not path or not isinstance(rule,str) or not rule:
            unknown+=1; return
        if stable:
            key=identity(producer,rule,path,stable)
        elif type(line) is int and line>=1 and type(col) is int and col>=1:
            key=identity(producer,rule,path,line,col)
        else:
            unknown+=1; return
        known[(key,severity)]+=1
    if tool=='ruff':
        for f in data:
            loc=f.get('location') or {}; add('ruff',f.get('code'),f.get('filename'),loc.get('row'),loc.get('column'),'unspecified')
    elif tool=='eslint':
        for f in data:
            for m in f['messages']:
                add('eslint',m.get('ruleId'),f.get('filePath'),m.get('line'),m.get('column'),{1:'warning',2:'error'}[m['severity']])
    elif tool=='sarif':
        for run in data['runs']:
            producer=run['tool']['driver']['name']
            for r in run['results']:
                locations=r.get('locations') or []
                if len(locations)!=1: unknown+=1; continue
                physical=locations[0].get('physicalLocation') or {}; artifact=physical.get('artifactLocation') or {}; region=physical.get('region') or {}
                if artifact.get('uriBaseId') or not artifact.get('uri'): unknown+=1; continue
                fp=r.get('fingerprints') or {}
                stable=fp if isinstance(fp,dict) and fp and all(isinstance(k,str) and isinstance(v,str) for k,v in fp.items()) else None
                add(producer,r.get('ruleId'),artifact['uri'],region.get('startLine'),region.get('startColumn',1),r.get('level','unspecified'),stable)
    else: raise ValueError('No individual identity adapter for this tool')
    return known,unknown


def delta(tool,before,after,bp,ap,broot='',aroot='',history=None,hp=None,hroot=''):
    compare(tool,before,after,bp,ap) # validates declared scope/config/producer/completeness
    a,ua=findings(tool,before,broot); b,ub=findings(tool,after,aroot)
    h=Counter(); uh=0
    if history is not None:
        compare(tool,history,before,hp,bp); h,uh=findings(tool,history,hroot)
    same=a&b; new=b-a; fixed=a-b
    old_ids={k for k,_ in a}; historical_ids={k for k,_ in h}
    returned=sum(n for (k,_),n in new.items() if k in historical_ids and k not in old_ids)
    # A severity change is counted as added+removed, never silently lost in net totals.
    changed={k for k,_ in new}&{k for k,_ in fixed}
    by_severity=Counter()
    for (_,severity),n in new.items():by_severity[severity]+=n
    return {'new_or_changed':sum(new.values()),'fixed_or_changed':sum(fixed.values()),'existing':sum(same.values()),
            'returned_candidates':returned if history is not None else None,'severity_changed_identity_count':len(changed),
            'new_by_severity':dict(by_severity),
            'unknown_before':ua,'unknown_after':ub,'unknown_history':uh if history is not None else None,
            'new_identity_samples':[{'identity':k,'severity':s,'count':n} for (k,s),n in sorted(new.items())[:8]],
            'identity_limit':'location-based unless analyzer supplies fingerprints; moved lines/renames may appear new/fixed; verify before gating',
            'provenance':'caller-attested, not independently verified','quality_proven':False}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('tool',choices=('ruff','eslint','sarif'));p.add_argument('--before',type=Path,required=True);p.add_argument('--after',type=Path,required=True);p.add_argument('--before-meta',type=Path,required=True);p.add_argument('--after-meta',type=Path,required=True);p.add_argument('--before-root',default='');p.add_argument('--after-root',default='');p.add_argument('--history',type=Path);p.add_argument('--history-meta',type=Path);p.add_argument('--history-root',default='');a=p.parse_args()
    if bool(a.history)!=bool(a.history_meta):p.error('Supply both history arguments')
    try: print(json.dumps(delta(a.tool,load(a.before),load(a.after),load(a.before_meta),load(a.after_meta),a.before_root,a.after_root,load(a.history) if a.history else None,load(a.history_meta) if a.history else None,a.history_root)))
    except (OSError,ValueError,KeyError,TypeError,AttributeError,RecursionError):p.exit(2,'Invalid/incomparable findings; no conclusion.\n')

if __name__=='__main__':main()
