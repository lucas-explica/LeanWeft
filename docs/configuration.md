# Optional native controls

Native sandbox and approval policy are authoritative. The default install adds no hooks. This opt-in guard handles direct file edits to protected configuration paths, not arbitrary shell, MCP, network, subprocesses, all aliases or hostile filesystem races. Hook errors or unsupported client versions may not block an action. It is a narrow defense-in-depth control, never a sandbox or complete prompt-injection solution.

Generate a fragment using a reviewed local checkout:

```sh
python tools/native_hook.py --fragment claude --recovery
python tools/native_hook.py --fragment codex --recovery
```

Inspect the absolute command paths, then manually merge only the desired hooks into `.claude/settings.json` or `.codex/hooks.json` (do not overwrite existing settings). Codex may require trusting the exact hook in its native UI; do not bypass that approval. Remove the added entries to roll back. Use the native clients' diagnostics to confirm the hook fires. No installation script edits permissions or enables hooks. `--recovery` adds a compact reminder only on resume/compact; it does not inject checkpoint content or write memory. Existing `eh-learn resume` performs recovery with scope, current diff and authorization verification. Keep checkpoints <=150 words; do not persist for read-only tasks. No transcript access.

The guard denies direct edits to known policy/ownership/native-config paths and Git metadata; it allows ordinary edits without granting any extra permission. Claude direct `Edit`/`Write`/`MultiEdit` and Codex `apply_patch` are supported by the fragment. Protect broader operations using native permissions, OS sandbox, reviewed allow/deny rules and repository protections. A denied edit is not permission to perform the same change through shell. Human-managed upgrade outside agent sessions is the intended policy-change path.

References for native contracts: [Claude hooks](https://code.claude.com/docs/en/hooks), [Codex hooks](https://developers.openai.com/codex/hooks). Hook payload tests are offline; live client validation is required before relying on enforcement.
