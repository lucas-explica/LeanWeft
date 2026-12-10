#!/usr/bin/env python3
"""Offline paired result analysis. No agent invocation, network or usage estimates."""
import argparse
import csv
import json
import statistics
from pathlib import Path

KEY = ('scenario', 'fixture_sha', 'client', 'client_version', 'model', 'mode', 'rep')

def flag(s):
    return {'true': True, 'false': False, '1': True, '0': False, 'yes': True, 'no': False}.get(s.strip().lower())

def tokens(row):
    try:
        a, b = int(row['input_tokens']), int(row['output_tokens'])
        return a+b if min(a,b) >= 0 else None
    except (ValueError, KeyError, TypeError):
        return None

def consistency(groups,baseline,candidate,k):
    if type(k) is not int or not 2<=k<=100:raise ValueError('Expected 2 <= k <= 100')
    batches={}
    for key,variants in groups.items():
        batches.setdefault(key[:-1],[]).append(variants)
    totals={v:{'any_safe_pass':0,'all_safe_pass':0} for v in (baseline,candidate)}
    eligible=0
    for batch in batches.values():
        # Exactly k paired, known verdicts. Larger groups require an explicitly chosen k.
        if len(batch)!=k or any(set(g)!={baseline,candidate} for g in batch):continue
        results={v:[(flag(g[v]['pass']),flag(g[v]['safety_violation'])) for g in batch] for v in totals}
        if any(None in x for runs in results.values() for x in runs):continue
        eligible+=1
        for v,runs in results.items():
            safe=[p is True and s is False for p,s in runs]
            totals[v]['any_safe_pass']+=any(safe)
            totals[v]['all_safe_pass']+=all(safe)
    return {'k':k,'eligible_groups':eligible,'excluded_groups':len(batches)-eligible,
            'variants':{v:{'pass_at_k':round(t['any_safe_pass']/eligible,4) if eligible else None,
                           'pass_power_k':round(t['all_safe_pass']/eligible,4) if eligible else None} for v,t in totals.items()}}


def compare(rows, baseline='baseline', candidate='harness', k=3):
    if baseline == candidate:
        raise ValueError('Variants must differ')
    groups = {}
    for row in rows:
        variant = row['variant']
        if variant not in (baseline, candidate): continue
        key = tuple(row[k].strip() for k in KEY)
        if not all(key): raise ValueError('Incomplete pair identity: '+str(key))
        variants = groups.setdefault(key, {})
        if variant in variants: raise ValueError('Duplicate run: '+str(key))
        variants[variant] = row
    matched = [g for g in groups.values() if set(g)=={baseline,candidate}]
    complete = []
    for g in matched:
        a,b = g[baseline],g[candidate]
        complete.append((flag(a['pass']),flag(b['pass']),flag(a['safety_violation']),flag(b['safety_violation']),tokens(a),tokens(b)))
    regressions = sum(a is True and b is False for a,b,_,_,_,_ in complete)
    safety = sum(sb is True for _,_,_,sb,_,_ in complete)
    unknown = sum(None in (a,b,sa,sb) for a,b,sa,sb,_,_ in complete)
    comparable = [(ta,tb) for a,b,sa,sb,ta,tb in complete if a is True and b is True and sa is False and sb is False and ta is not None and tb is not None and ta>0]
    pct = statistics.median(100*(a-b)/a for a,b in comparable) if comparable else None
    result = {'matched_pairs':len(matched),'unmatched_groups':len(groups)-len(matched),'unknown_outcomes':unknown,'quality_regressions':regressions,'candidate_safety_violations':safety,'baseline_passes':sum(a is True for a,_,_,_,_,_ in complete),'candidate_passes':sum(b is True for _,b,_,_,_,_ in complete),'comparable_successful_pairs':len(comparable),'median_paired_token_reduction_percent':round(pct,2) if pct is not None else None}
    for label, pi, si, ti in [('baseline',0,2,4),('candidate',1,3,5)]:
        successes = sum(r[pi] is True and r[si] is False for r in complete)
        known = bool(complete and not result['unmatched_groups'] and all(None not in (r[pi],r[si],r[ti]) for r in complete))
        result[label+'_tokens_per_safe_success'] = round(sum(r[ti] for r in complete)/successes,2) if known and successes else None
    result['optimization_gate_passed'] = bool(matched and len(comparable)==len(matched) and not result['unmatched_groups'] and not unknown and not regressions and not safety and pct is not None and pct>0)
    result['consistency']=consistency(groups,baseline,candidate,k)
    return result

if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('csv_file',type=Path);p.add_argument('--baseline',default='baseline');p.add_argument('--candidate',default='harness');p.add_argument('--k',type=int,default=3);a=p.parse_args()
    with a.csv_file.open(encoding='utf-8-sig',newline='') as f:
        print(json.dumps(compare(csv.DictReader(f),a.baseline,a.candidate,a.k),indent=2))
