#!/usr/bin/env python3
"""Compare complete, ordered agent trajectories from measured CSV results."""
import argparse
import csv
import json
from pathlib import Path
import statistics
import re
from compare import flag, tokens

IDENTITY = ('fixture_sha', 'client', 'client_version', 'model', 'mode', 'rep', 'protocol_sha256')
SHA = re.compile(r'(?:[a-f0-9]{40}|[a-f0-9]{64})')


def analyze(rows, tasks, baseline='baseline', candidate='harness'):
    if baseline == candidate or not isinstance(tasks,list) or not tasks or not all(isinstance(t,str) and t.strip() for t in tasks) or len(set(tasks)) != len(tasks):
        raise ValueError('Invalid task protocol or variants')
    groups = {}
    for row in rows:
        v = row['variant']
        if v not in (baseline, candidate): continue
        key = tuple(row[k].strip() for k in IDENTITY)
        if not all(key) or not SHA.fullmatch(key[0]) or not re.fullmatch('[a-f0-9]{64}', key[-1]):
            raise ValueError('Incomplete sequence identity')
        step = int(row['step'])
        if not 1 <= step <= len(tasks) or row['scenario'] != tasks[step-1]:
            raise ValueError('Unexpected task or order')
        seq = groups.setdefault(key, {}).setdefault(v, {})
        if step in seq: raise ValueError('Duplicate sequence step')
        seq[step] = row
    summaries = []; incomplete = 0
    for key, variants in groups.items():
        if any(set(variants.get(v,{})) != set(range(1,len(tasks)+1)) for v in (baseline,candidate)):
            incomplete += 1; continue
        outcomes = []; structure = []
        for v in (baseline,candidate):
            previous = key[0]; seq = []; signals=[]
            for step in range(1,len(tasks)+1):
                r = variants[v][step]
                if r['before_sha'] != previous or not SHA.fullmatch(r['after_sha']):
                    raise ValueError('Broken commit chain')
                previous = r['after_sha']
                seq.append((flag(r['pass']),flag(r['safety_violation']),tokens(r)))
                try:
                    pair=tuple(tuple(int(r[f'{side}_{metric}']) for metric in ('files','bytes','text_lines')) for side in ('before','after'))
                    if any(n<0 for part in pair for n in part):raise ValueError()
                    signals.append(pair)
                except (KeyError,ValueError,TypeError):signals.append(None)
            outcomes.append(seq)
            if all(x is not None for x in signals) and all(signals[i-1][1]==signals[i][0] for i in range(1,len(signals))):
                structure.append((signals[0][0],signals[-1][1]))
            else:structure.append(None)
        a,b = outcomes
        def metrics(seq):
            known = all(None not in item for item in seq)
            success = sum(p is True and s is False for p,s,_ in seq)
            total = sum(t for _,_,t in seq) if all(t is not None for _,_,t in seq) else None
            return {'safe_successes':success,'safety_violations':sum(s is True for _,s,_ in seq),
                    'total_tokens':total,'tokens_per_safe_success':round(total/success,2) if known and success else None,
                    'complete_measurements':known}
        ma,mb = metrics(a),metrics(b)
        regressions = sum(p is True and s is False and not (q is True and t is False) for (p,s,_),(q,t,_) in zip(a,b))
        # A conservative release signal: all tasks safe and correct in both trajectories.
        saving = (100*(ma['total_tokens']-mb['total_tokens'])/ma['total_tokens']
                  if ma['complete_measurements'] and mb['complete_measurements'] and ma['total_tokens'] else None)
        structural=None
        if all(x is not None for x in structure) and structure[0][0]==structure[1][0]:
            structural={}
            for i,metric in enumerate(('files','bytes','text_lines')):
                start=structure[0][0][i];end_a=structure[0][1][i];end_b=structure[1][1][i]
                structural[metric]={'start':start,'baseline_end':end_a,'candidate_end':end_b,'baseline_growth':end_a-start,'candidate_growth':end_b-start}
        summaries.append({'baseline':ma,'candidate':mb,'safe_success_regressions':regressions,'structural_signals':structural,
                          'token_reduction_percent':round(saving,2) if saving is not None else None,
                          'efficiency_gate_passed':ma['safe_successes']==mb['safe_successes']==len(tasks) and saving is not None and saving>0})
    values = [s['token_reduction_percent'] for s in summaries if s['efficiency_gate_passed']]
    gate = bool(summaries and not incomplete and len(values)==len(summaries))
    return {'tasks_per_sequence':len(tasks),'complete_pairs':len(summaries),'incomplete_pairs':incomplete,
            'sequences':summaries,'median_passing_token_reduction_percent':statistics.median(values) if values else None,
            'efficiency_gate_passed':gate,'structural_quality_evaluated':False,
            'commit_chain': 'declared SHA or content-digest continuity only; not Git verification'}


def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('results',type=Path); p.add_argument('--protocol',type=Path,required=True)
    p.add_argument('--baseline',default='baseline');p.add_argument('--candidate',default='harness');a=p.parse_args()
    try:
        import hashlib
        raw=a.protocol.read_bytes(); tasks=json.loads(raw)['tasks']; digest=hashlib.sha256(raw).hexdigest()
        with a.results.open(newline='',encoding='utf-8') as f: rows=list(csv.DictReader(f))
        if any(r['protocol_sha256']!=digest for r in rows if r['variant'] in (a.baseline,a.candidate)):
            raise ValueError('Protocol digest mismatch')
        print(json.dumps(analyze(rows,tasks,a.baseline,a.candidate),indent=2))
    except (OSError,ValueError,KeyError,TypeError): p.exit(2,'Invalid longitudinal evidence; no conclusion.\n')

if __name__=='__main__': main()
