# Installation and maintenance

Run commands from a trusted LeanWeft checkout outside the target project (Python 3.11+). For a manual installation without Python, see the [adapters](../adapters/README.md). The target must be an existing directory, which may be empty. For a new project, the managed path is recommended; it installs the engineering core with one automatic router, adds no model calls and creates a local ownership receipt. The legacy `install.py` still supports no-receipt and global/copy-only modes. All writes below are previewed by default; append `--apply` only after reviewing and authorizing. Stop agents before modifying their installation; use a single writer. Never run lifecycle operations against a concurrently edited workspace.

```sh
python tools/manage.py install --project /path/to/project --target claude
python tools/manage.py install --project /path/to/project --target claude --apply
python tools/manage.py status --project /path/to/project --target claude
python tools/manage.py doctor --project /path/to/project --target claude
python tools/manage.py upgrade --project /path/to/project --target claude
python tools/manage.py diff --project /path/to/project --target claude
python tools/manage.py upgrade --project /path/to/project --target claude --apply
python tools/manage.py rollback --project /path/to/project --target claude --apply
python tools/manage.py uninstall --project /path/to/project --target claude --apply
```

Use `--target codex` for Codex. Experimental `--target antigravity` uses the lean/solve profile only, bundling the missing core stages as on-demand references. It does not install native specialists, setup/finalize, global configuration, hooks or monitoring. Use copy-only for unsupported features. The same `.agents/skills/` and `AGENTS.md` paths can be consumed by Codex and Antigravity: keep one managed owner; use its receipt for maintenance, and reconcile before changing owners. No automatic migration. A CLI path or successful install does not prove live discovery. For Claude/Codex, `--skills core` (default for new installs, including manual onboard), `--skills lean` (router only), `--skills all`, or an explicit list selects a complete managed set. Core can include explicit extras, for example `--skills core prune`. During upgrade, omitted selection follows the recorded profile and extras, or preserves an explicitly selected exact list. Profile changes are visible as `added_skills`, `removed_skills` and file changes in the preview; nothing is written without `--apply`. `--agents` or `--no-agents` changes optional specialists; omitted during upgrade preserves them. Do not mix unmanaged installs of additional paths with managed ownership without review. `diff` is intentionally verbose and read-only: use path-only `upgrade` preview for routine work.

Legacy receipts and exact adoption do not prove whether the old list was a profile or a custom selection. They remain pinned to their installed set until the user explicitly chooses a profile or exact list. `doctor`, `status` and upgrade previews report `selection: null`, `missing_core_skills` and `suggested_core_selection` (core plus any existing extras). To opt in to future core changes, preview `upgrade --skills core` with any reported extras, then apply only after review. To add just onboarding to a custom selection, specify the complete current list plus `onboard`. No profile migration is inferred from an identical set of names.

## Project initialization (optional)

Setup records a project profile, not application code. To use the temporary native setup skill, run `python install.py --project /path/to/project --target claude --setup --dry-run` with the same skill and agent selection as the runtime installation. Review the preview, then remove `--dry-run` if approved. Reload the client and invoke `/eh-setup persist; learning enabled` (or `learning disabled`); use `$eh-setup` for Codex. If invocation is unavailable, read the installed skill directly. Review the resulting profile and run the printed finalize command yourself. Finalize verifies the receipt and surviving hashes before removing the temporary setup skill. The receipt is not owned by the lifecycle manager. Alternatively, paste [the setup prompt](../setup/BOOTSTRAP.md) without installing anything.

For an unmanaged runtime-only install, omit `--setup`. Global installation is supported only for Claude runtime (`python install.py --global`); specialists remain opt-in. Do not install concurrently. The unmanaged installer publishes new files with hard links; if the filesystem does not support them, use manual adapters or copy-only mode.

## Adopt an exact earlier installation

Supply a trusted local checkout of the exact prior version. Specify the exact prior selection (`--skills lean`, `--skills core` if supported by that source, `--skills all`, or exact names). The manager renders the selected previous runtime without executing that checkout, checks all expected bytes, and records ownership only if every selected file matches. No silent adoption or overwrite. For example:

```sh
python tools/manage.py adopt --project /path/to/project --target claude --previous /path/to/previous-checkout --skills lean
```

Review, repeat with `--apply`, then preview upgrade. If customized or partially installed, preserve files and reconcile manually. The manager never adopts a merged user `AGENTS.md` or changed rules. With an existing Codex `AGENTS.md`, use the documented manual merge and copy-only mode instead of granting ownership of that file.

## Ownership and recovery

`.leanweft/managed-<target>.json` records version, exact selection, SHA-256 of managed runtime files and the official upstream URL with a locally observed checkout revision when available. Archives, dirty or unverifiable checkouts report a null revision; prior receipts remain valid. The revision describes locally observed Git state, not signature verification, permission or proof of artifact provenance. The upstream URL identifies the canonical project even for an archive; it is not an assertion of where the bytes were obtained. No absolute local paths are stored; use already installed references or an explicitly trusted checkout, not a disk-wide search; one bounded previous state enables rollback. A journal is written exclusively before mutations. If interrupted, stop all writers and run `recover` (preview, then `--apply`). Recovery reverts only when each current file equals the recorded before or after content; unrelated changes cause refusal. After success the journal is removed. Uninstall removes only unchanged managed files and receipt; memory, settings, external skills and local extensions are preserved. Empty directories may remain. No automatic download, update, global permission change or new dependency. Hashes detect modifications, not hostile users who can rewrite both receipt and files. This is a local single-writer tool, not a hostile-filesystem transaction system. Review the source and protect ownership records.

## Memory protection and approved capabilities

Run `doctor` to check native client availability, ownership, Git ignore status and tracked memory. In a standard local Git repository, preview `protect-memory` and then `--apply` to append `/.leanweft/` to `.git/info/exclude` without editing the shared `.gitignore`. It refuses already-tracked memory and worktree layouts; review those manually. This is not a secret scanner; never put secrets in memory. Review what is ignored before any commit.

If persistence is authorized, keep `.leanweft/DECISIONS.json` as a compact array of at most 20 exact decisions (not executable configuration). Each entry has `kind` (`skill`/`tool`/`library`), `name`, `version`, `scope`, `need`, `source`, `approval`, `status` (`pilot`/`approved`/`retired`) and `sha256` of the reviewed artifact. For tools with several files use a reviewed artifact/lockfile digest and identify it in `source`. Validate with `python tools/decisions.py /path/to/project/.leanweft/DECISIONS.json`. Never infer new permission from a record; stale versions require review. Load records only for a relevant gap. Keep third-party tool/skill installation outside runtime ownership.

## Unmanaged installation or customized files

Use a trusted checkout and the [manual adapter guide](../adapters/README.md) or `install.py --dry-run`. The unmanaged installer adds missing files and refuses differing files. Compare conflicts against the exact previously rendered runtime (render into a disposable directory if necessary). Review a manual merge for customized rules, particularly `AGENTS.md` and `CLAUDE.md`. Remove obsolete files only after verifying their ownership and reviewing the exact paths. Never replace a whole configuration directory. Reload the client after approved changes.

To opt into the engineering core in an existing router-only installation, preview `upgrade --skills core`, then repeat with `--apply`. This selects a profile; retain any desired extra managed skills explicitly (e.g. `--skills core prune`). To select only the router use `--skills lean`. For legacy receipts without a selection, upgrade preserves the installed skill set; for recorded profiles it previews the current profile contents. Use Vercel's own lifecycle for externally managed skills.
