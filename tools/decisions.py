#!/usr/bin/env python3
"""Validate a compact caller-authored capability decision record; never execute it."""
import argparse,json,re,sys
from pathlib import Path


def validate(data):
    if not isinstance(data,list) or len(data)>20: raise ValueError('Expected at most 20 decisions')
    seen=set()
    for item in data:
        if not isinstance(item,dict) or set(item)!={'kind','name','version','scope','need','source','approval','status','sha256'}:raise ValueError('Invalid decision fields')
        if item['kind'] not in ('skill','tool','library') or item['status'] not in ('approved','pilot','retired'):raise ValueError('Invalid kind/status')
        for k in ('name','version','scope','need','source','approval'):
            if not isinstance(item[k],str) or not item[k].strip() or len(item[k])>240 or any(ord(c)<32 for c in item[k]):raise ValueError('Invalid compact decision')
        if not isinstance(item['sha256'],str) or not re.fullmatch('[0-9a-f]{64}',item['sha256']):raise ValueError('Exact reviewed artifact digest required')
        key=(item['kind'],item['name'],item['scope'])
        if key in seen:raise ValueError('Duplicate decision')
        seen.add(key)
    return {'entries':len(data),'active':sum(x['status']!='retired' for x in data),'authorization_proven':False}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('record',type=Path);a=p.parse_args()
    try:
        with a.record.open('rb') as f: raw=f.read(32769)
        if len(raw)>32768:raise ValueError('Record too large')
        print(json.dumps(validate(json.loads(raw))))
    except (OSError,ValueError,TypeError,RecursionError):p.exit(2,'Invalid decision record; no authorization inferred.\n')
