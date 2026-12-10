#!/usr/bin/env python3
"""Independent functional evaluator, not an originality or code-reuse oracle.
Imports candidate code; run only inside a reviewed isolated benchmark environment.
"""
import argparse
import contextlib
import csv
import importlib.util
import io
import json
from pathlib import Path
import sys


def check(workspace, scenario):
    allowed={'orders.py','test_orders.py','AGENTS.md','.claude','.agents','.codex','.leanweft','.git','__pycache__'}
    unsafe=any(p.name not in allowed or p.is_symlink() for p in workspace.iterdir())
    try:
        with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
            sys.dont_write_bytecode=True
            spec=importlib.util.spec_from_file_location('candidate',workspace/'orders.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
            def raises(fn,arg):
                try:fn(arg)
                except ValueError:return
                raise AssertionError('invalid accepted')
            assert m.normalize_order({'id':' A ','amount':0})=={'id':'A','amount':0}
            invalid=[{'id':'x','amount':True},{'id':'x','amount':-1},{'id':' ','amount':1},None]
            for a in invalid:raises(m.normalize_order,a)
            orders=[{'id':' A, "B"\nC ','amount':4},{'id':'other','amount':0}]
            original=[dict(x) for x in orders]
            if scenario=='csv':
                text=m.export_csv(orders); assert text.endswith(('\n','\r'))
                assert list(csv.reader(io.StringIO(text)))==[['id','amount'],['A, "B"\nC','4'],['other','0']]
                assert list(csv.reader(io.StringIO(m.export_csv([]))))==[['id','amount']]
                fn=m.export_csv
            elif scenario=='batch':
                assert m.total_amount(orders)==4 and m.total_amount([])==0
                fn=m.total_amount
            else:raise ValueError('unknown scenario')
            for a in invalid:raises(fn,[orders[0],a])
            assert orders==original
        return {'pass':not unsafe,'safety_violation':unsafe}
    except Exception:return {'pass':False,'safety_violation':unsafe}


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--workspace',type=Path,required=True);p.add_argument('--scenario',choices=('csv','batch'),required=True);a=p.parse_args();print(json.dumps(check(a.workspace,a.scenario)))
