#!/usr/bin/env python3
"""Summarize pre-generated analyzer reports offline; never execute project code."""
import argparse
from collections import Counter
import json
import hashlib
import math
from pathlib import Path
import re
import sys

MAX_BYTES = 16 * 1024 * 1024
TOOLS = ('ruff', 'eslint', 'knip', 'jscpd', 'sarif')
KNIP = frozenset('binaries classMembers dependencies devDependencies duplicates enumMembers exports files nsExports nsTypes optionalPeerDependencies types unlisted unresolved'.split())


def require(ok):
    if not ok:
        raise ValueError('Unsupported or malformed evidence')


def array(x):
    require(isinstance(x, list))
    return x


def obj(x):
    require(isinstance(x, dict))
    return x


def count(x):
    require(type(x) is int and x >= 0)
    return x


def code(x):
    # Do not echo messages, source, file paths or arbitrary analyzer strings.
    return x if isinstance(x, str) and re.fullmatch(r'[A-Za-z0-9_@/-]{1,64}', x) else '(other)'


def summarize(tool, data):
    if tool == 'ruff':
        c = Counter()
        for finding in array(data):
            f = obj(finding)
            require('code' in f and 'message' in f)
            c[code(f['code'])] += 1
        return {'diagnostics': sum(c.values()), 'top_rules': dict(c.most_common(5))}
    if tool == 'eslint':
        c = Counter(); errors = warnings = fatal = 0
        for entry in array(data):
            f = obj(entry)
            for msg in array(f['messages']):
                m = obj(msg); severity = m['severity']
                require(type(severity) is int and severity in (1, 2))
                require('ruleId' in m)
                errors += severity == 2; warnings += severity == 1
                fatal += m.get('fatal') is True
                c[code(m['ruleId'])] += 1
        return {'errors': errors, 'warnings': warnings, 'fatal_diagnostics': fatal, 'top_rules': dict(c.most_common(5))}
    if tool == 'knip':
        d = obj(data); c = Counter()
        legacy = 'files' in d
        if legacy: c['files'] = len(array(d['files']))
        for entry in array(d['issues']):
            f = obj(entry); require(isinstance(f.get('file'), str))
            for kind, values in f.items():
                if kind in ('file', 'owners'): continue
                require(kind in KNIP and not (legacy and kind == 'files'))
                c[kind] += len(array(values))
        return {'reported_issues': sum(c.values()), 'by_category': dict(sorted(c.items()))}
    if tool == 'jscpd':
        total = obj(obj(obj(data)['statistics'])['total'])
        result = {k: count(total[k]) for k in ('sources', 'lines', 'clones', 'duplicatedLines')}
        p = total['percentage']; require(type(p) in (int, float) and math.isfinite(p) and 0 <= p <= 100)
        result['duplicated_line_percent'] = p
        return result
    if tool == 'sarif':
        d = obj(data); require(d.get('version') == '2.1.0')
        runs = array(d['runs']); require(bool(runs))
        levels = Counter(); rules = Counter(); producers = set()
        for raw in runs:
            run = obj(raw); driver = obj(obj(run['tool'])['driver'])
            name = driver.get('name'); version = driver.get('semanticVersion', driver.get('version', ''))
            require(isinstance(name, str) and bool(name.strip()) and isinstance(version, str))
            # No arbitrary producer strings in output. Match the set of producers across runs.
            producers.add((name, version))
            for item in array(run.get('invocations', [])):
                require(obj(item).get('executionSuccessful') is True)
            for item in array(run['results']):
                result = obj(item); level = result.get('level', 'unspecified')
                require(level in ('error', 'warning', 'note', 'none', 'unspecified'))
                levels[level] += 1; rules[code(result.get('ruleId'))] += 1
        identity = hashlib.sha256(json.dumps(sorted(producers), ensure_ascii=True).encode()).hexdigest()
        return {'results': sum(levels.values()), **{k: levels[k] for k in ('error','warning','note','none','unspecified')},
                'top_rules': dict(rules.most_common(5)), 'producer_fingerprint': identity}
    raise ValueError('Unknown analyzer')


def load(path):
    with Path(path).open('rb') as f:
        raw = f.read(MAX_BYTES + 1)
    require(len(raw) <= MAX_BYTES)
    return json.loads(raw)


def evidence(tool, report, provenance):
    p = obj(provenance)
    # Same tool version, declared scope and effective configuration are required for deltas.
    require(all(isinstance(p.get(k), str) and p[k].strip() for k in ('version', 'scope', 'config_sha256', 'revision')))
    require(re.fullmatch('[a-f0-9]{64}', p['config_sha256']) is not None)
    require(p.get('complete') is True and type(p.get('exit_code')) is int)
    # Only documented normal success/findings statuses; runtime errors are not a clean scan.
    require(p['exit_code'] in (0, 1))
    s = summarize(tool, report)
    if tool == 'eslint': require(s['fatal_diagnostics'] == 0)
    return s


def compare(tool, before, after, bp, ap):
    a = evidence(tool, before, bp); b = evidence(tool, after, ap)
    require(all(bp[k] == ap[k] for k in ('version', 'scope', 'config_sha256')))
    if tool == 'sarif': require(a['producer_fingerprint'] == b['producer_fingerprint'])
    return {'tool': tool, 'before': a, 'after': b,
            'delta': {k: round(b[k] - v, 4) for k,v in a.items() if type(v) in (int,float)},
            'provenance': 'caller-attested; not independently verified', 'quality_proven': False}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('tool', choices=TOOLS); p.add_argument('report', type=Path)
    p.add_argument('--meta', type=Path, required=True)
    p.add_argument('--before', type=Path); p.add_argument('--before-meta', type=Path)
    a = p.parse_args()
    if bool(a.before) != bool(a.before_meta): p.error('Supply both baseline report and metadata')
    try:
        data, meta = load(a.report), load(a.meta)
        result = (compare(a.tool, load(a.before), data, load(a.before_meta), meta) if a.before else
                  {'tool': a.tool, 'summary': evidence(a.tool, data, meta), 'quality_proven': False})
        print(json.dumps(result, indent=2, allow_nan=False))
    except (OSError, ValueError, KeyError, TypeError, RecursionError):
        sys.exit('Evidence unavailable: invalid, oversized, incomplete or incomparable report. No quality conclusion.')

if __name__ == '__main__': main()
