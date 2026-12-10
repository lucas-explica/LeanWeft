"""Run from LeanWeft root. Preview by default; --apply writes reviewed changes."""
import argparse
import difflib
from pathlib import Path

p=argparse.ArgumentParser(); p.add_argument('--apply',action='store_true'); args=p.parse_args()
root=Path.cwd(); changes={}
def edit(name, pairs):
    path=root/name; old=path.read_text(encoding='utf-8'); new=old
    for a,b in pairs:
        if new.count(a)!=1: raise SystemExit(f'Unexpected source: {name}: {a[:80]}')
        new=new.replace(a,b,1)
    changes[path]=(old,new)

monitor='''def monitor(root, target, apply=False):
    """Configure only a project-local status line; refuse conflicts."""
    require(target == 'claude', 'Monitoring helper supports Claude Code only')
    name = '.claude/settings.local.json'
    require(shutil.which('git'), 'Git required to verify local settings privacy')
    require(load_manifest(root, target) is not None, 'Managed installation required')
    helper = ROOT / 'tools/claude_statusline.py'
    require(helper.is_file() and not helper.is_symlink(), 'Missing trusted status helper')
    # Reject shell metacharacters rather than interpolate unsafe paths.
    paths = [Path(sys.executable).resolve().as_posix(), helper.resolve().as_posix()]
    require(all(re.fullmatch(r'[A-Za-z0-9_./: ()-]+', x) for x in paths), 'Unsupported command path; configure manually')
    desired = {'type': 'command', 'command': ' '.join('"'+x+'"' for x in paths), 'padding': 1}
    raw = read(root, name)
    settings = json.loads(raw) if raw is not None else {}
    require(isinstance(settings, dict), 'Settings must be a JSON object')
    require('statusLine' not in settings or settings['statusLine'] == desired, 'Existing statusLine conflict; review manually')
    g = ['git', '-C', str(root)]
    tracked = subprocess.run([*g, 'ls-files', '--', name], capture_output=True, timeout=10, check=True)
    require(not tracked.stdout, 'Local settings already tracked; review manually')
    ignored = subprocess.run([*g, 'check-ignore', '--no-index', '--', name], capture_output=True, timeout=10)
    require(ignored.returncode == 0, 'Local settings not ignored; approve local Git exclude separately')
    changed = settings.get('statusLine') != desired
    if apply and changed:
        settings['statusLine'] = desired
        replace(root, name, raw, serialize(settings))
    return {'operation':'monitor', 'applied':apply and changed, 'path':name,
            'statusLine':desired, 'changed':changed, 'native_behavior_verified':False}


def summarize(result):
    result = dict(result)
    if 'files' in result:
        files = result.pop('files')
        result['file_counts'] = {s:sum(v == s for v in files.values()) for s in ('ok','missing','modified')}
        result['conflicts'] = {k:v for k,v in files.items() if v != 'ok'}
    return result


'''
edit('tools/manage.py', [
("def main():\n",monitor+"def main():\n"),
("'diff','protect-memory'))", "'diff','protect-memory','monitor'))"),
("    if operation=='protect-memory': return protect_memory(root,apply)","    if operation=='protect-memory': return protect_memory(root,apply)"),
("    m=load_manifest(root,target)\n    if operation in ('status','doctor'):","    if operation=='monitor': return monitor(root,target,apply)\n    m=load_manifest(root,target)\n    if operation in ('status','doctor'):"),
("p.add_argument('--previous',type=Path);", "p.add_argument('--summary',action='store_true'); p.add_argument('--previous',type=Path);"),
("    try: print(json.dumps(operate(a.project,a.target,a.operation,a.skills,a.agents,a.previous,a.apply),indent=2))", "    try:\n        result = operate(a.project,a.target,a.operation,a.skills,a.agents,a.previous,a.apply)\n        print(json.dumps(summarize(result) if a.summary else result,indent=2))")])
edit('MAINTENANCE.md',[("Inspect only relevant local paths, including the matching `.leanweft/managed-<target>.json` and transaction receipt.","Inspect only relevant local paths. Check receipt existence; let the manager validate hashes without printing the receipt. Use one agent, no subagents by default."),("Reuse an explicitly trusted external checkout if available.","First check an explicitly trusted external checkout or a known sibling checkout; ask if unknown. Read local documentation before remote retrieval. Reuse the checkout if trusted."),("use `python tools/manage.py status --project <absolute-project> --target <claude-or-codex>` and the same command with `doctor`.","use `python tools/manage.py doctor --summary --project <absolute-project> --target <claude-or-codex>`. This includes status; do not repeat it."),("Run status and doctor again", "Run doctor with `--summary` again"),("Memory protection uses the existing `protect-memory` operation; never automatically untrack files.","If doctor reports unprotected memory, offer the existing `protect-memory` preview and request approval separately; never automatically untrack files."),("Inspect and merge only the `statusLine` property, preserve other settings, and ask before replacing an existing status line or changing ignore rules.","Use `python tools/manage.py monitor --project <absolute-project> --target claude` for preview, then repeat with `--apply` after approval. The manager preserves other settings and refuses existing conflicting status lines or unignored settings. Review and authorize any local ignore change separately; never overwrite a conflicting status line automatically.")])
edit('runtime/skills/eh-solve/references/security.md',[("Read existing checks/config and relevant code; collect comparable evidence before changes.","Read existing checks/config and relevant code; collect comparable evidence before changes. Map entry points and trust boundaries first; inspect relevant files in bounded batches, avoid dumping entire trees or raw reports, and expand only for material coverage gaps. Do not omit relevant code merely to save tokens.")])
edit('docs/monitoring.md',[("### Configure for one project\n", "### Configure for one project\n\nFor a managed Claude installation, preview `python tools/manage.py monitor --project <absolute-project> --target claude` from the trusted checkout. After approval repeat with `--apply`. The command refuses tracked or unignored local settings and conflicting status lines; review local Git exclude changes separately. Reload the client and verify actual display. The manual workflow below remains available.\n")])
for path,(old,new) in changes.items():
    print(''.join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),fromfile=str(path.relative_to(root)),tofile=str(path.relative_to(root)))))
if args.apply:
    for path,(old,new) in changes.items():
        if path.read_text(encoding='utf-8')!=old: raise SystemExit(f'Changed: {path}')
    for path,(_,new) in changes.items(): path.write_text(new,encoding='utf-8')
