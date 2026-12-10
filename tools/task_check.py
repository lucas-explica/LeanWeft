#!/usr/bin/env python3
"""Task checkpoints using existing growth/evidence/regression adapters; no analyzer execution."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
from growth_report import report
from evidence_report import load, compare
from regression import delta


def start(project):
    return {'schema':1,'growth':report(project,'HEAD'),'note':'Capture before edits. Dirty baseline cannot attribute all change to this task.'}


def finish(project,baseline,tool=None,before=None,after=None,bp=None,ap=None):
    if baseline.get('schema')!=1:raise ValueError('Invalid baseline')
    old=baseline['growth']; now=report(project,old['base_commit']); clean=old['tracked_changed_paths']==0 and old['untracked_paths']==0
    keys=('tracked_changed_paths','tracked_added_paths','tracked_text_net_lines','untracked_paths','tracked_manifest_path_hints','untracked_manifest_path_hints')
    result={'growth':now,'clean_baseline':clean,'observed_delta':{k:now[k]-old[k] for k in keys},'review_growth':any(now[k]>old[k] for k in ('tracked_added_paths','tracked_text_net_lines','untracked_paths','tracked_manifest_path_hints','untracked_manifest_path_hints')),'quality_proven':False}
    if tool:
        result['evidence']=compare(tool,before,after,bp,ap)
        if tool in ('ruff','eslint','sarif'):
            r=delta(tool,before,after,bp,ap,str(Path(project).resolve()),str(Path(project).resolve()))
            result['regression']=r;result['review_regression']=bool(r['new_or_changed'] or r['unknown_before'] or r['unknown_after'])
    else:result['evidence']='not supplied; no analyzer conclusion'
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--project',type=Path,required=True);s=p.add_subparsers(dest='action',required=True);s.add_parser('start');f=s.add_parser('finish');f.add_argument('--baseline',type=Path,required=True);f.add_argument('--tool',choices=('ruff','eslint','sarif','knip','jscpd'));f.add_argument('--before',type=Path);f.add_argument('--after',type=Path);f.add_argument('--before-meta',type=Path);f.add_argument('--after-meta',type=Path);a=p.parse_args()
    if a.action=='start':r=start(a.project)
    else:
        inputs=[a.before,a.after,a.before_meta,a.after_meta]
        if (a.tool and not all(inputs)) or (not a.tool and any(inputs)):p.error('Supply tool and all four report/provenance files together')
        r=finish(a.project,load(a.baseline),a.tool,*[load(x) if x else None for x in inputs])
    print(json.dumps(r))

if __name__=='__main__':
    try:main()
    except (OSError,ValueError,KeyError,TypeError,AttributeError,subprocess.SubprocessError,RecursionError):sys.exit('Task evidence unavailable; no quality conclusion.')
