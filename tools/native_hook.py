#!/usr/bin/env python3
"""Opt-in narrow native guard and compact recovery reminder; no LLM or network."""
import argparse
import json
from pathlib import Path
import re
import sys

# Protect only known harness policy/ownership and native permission/hook files.
PROTECTED=re.compile(r'(^|/)(?:\.git(?:/|$)|\.leanweft/(?:managed-[^/]+\.json|transaction-[^/]+\.json)|\.claude/(?:settings(?:\.local)?\.json|rules/eh-runtime\.md)|\.codex/(?:config\.toml|hooks\.json)|agents\.md|claude\.md)$')


def protected(path,cwd=None):
    if not isinstance(path,str) or not path: return True
    normalized=path.replace('\\','/').rstrip('/')
    # Check case-folded text as Windows filesystems may be case-insensitive.
    normalized=normalized.lower()
    if PROTECTED.search(normalized) or '/.git/' in '/'+normalized or '..' in normalized.split('/'):return True
    try:
        if cwd:
            actual=(Path(cwd)/path).resolve().as_posix().lower()
            return bool(PROTECTED.search(actual) or '/.git/' in actual)
    except (OSError,RuntimeError,ValueError):return True
    return False


def decide(payload):
    event=payload.get('hook_event_name')
    if event=='SessionStart' and payload.get('source') in ('resume','compact'):
        # No checkpoint content injection. The agent verifies scope and permissions itself.
        return {'hookSpecificOutput':{'hookEventName':'SessionStart','additionalContext':'LeanWeft resume: read .leanweft/STATE.md only if relevant and authorized; verify current diff, scope and approvals; reuse evidence, do not restart discovery.'}}
    if event!='PreToolUse': return {}
    tool=payload.get('tool_name'); data=payload.get('tool_input')
    if not isinstance(data,dict): return denial() if tool in ('Edit','Write','MultiEdit','apply_patch') else {}
    if tool in ('Edit','Write','MultiEdit'):
        if protected(data.get('file_path'),payload.get('cwd')): return denial()
    elif tool=='apply_patch':
        patch=data.get('command')
        if not isinstance(patch,str):return denial()
        paths=re.findall(r'^\*\*\* (?:Add File|Update File|Delete File|Move to): (.+)$',patch,re.M)
        if not paths or any(protected(p,payload.get('cwd')) for p in paths):return denial()
    return {}


def denial():
    return {'hookSpecificOutput':{'hookEventName':'PreToolUse','permissionDecision':'deny','permissionDecisionReason':'LeanWeft protected configuration path or unrecognized edit. Use separately reviewed human-managed lifecycle.'}}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--fragment',choices=('claude','codex'));p.add_argument('--recovery',action='store_true');a=p.parse_args()
    if a.fragment:
        # Print only, never change settings. User reviews absolute paths and shell quoting.
        import shlex,subprocess,os
        argv=[sys.executable,str(Path(__file__).resolve())]
        command=subprocess.list2cmdline(argv) if os.name=='nt' else shlex.join(argv)
        handler={'type':'command','command':command,'timeout':5}
        result={'hooks':{'PreToolUse':[{'matcher':'Edit|Write|MultiEdit' if a.fragment=='claude' else 'apply_patch','hooks':[handler]}]}}
        if a.recovery:result['hooks']['SessionStart']=[{'matcher':'resume|compact','hooks':[handler]}]
        print(json.dumps(result,indent=2));return
    try:
        raw=sys.stdin.buffer.read(2*1024*1024+1)
        if len(raw)>2*1024*1024: raise ValueError('oversized')
        data=json.loads(raw); result=decide(data)
        if result:print(json.dumps(result))
    except (ValueError,TypeError,AttributeError,RecursionError):
        # Fail visibly rather than implying protection on malformed input.
        print('LeanWeft hook input invalid; verify native hook configuration.',file=sys.stderr);sys.exit(2)

if __name__=='__main__':main()
