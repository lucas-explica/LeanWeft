# Adaptive Skill Resolver

An on-demand workflow bundled with the router, not a runtime service or required package manager. The standalone command remains optional. It is intended for a verified capability gap or explicit request; ordinary tasks and offline mode stay unchanged.

## Start

Ask the agent: `Use LeanWeft to find a skill for this capability gap and, after my approval, install and verify it.` No additional skill selection or manual command construction is required in a current router installation. The agent uses the installed or bundled procedure. If a trusted checkout, client capability or authorization is missing, it reports the blocker rather than inventing an install.

For advanced users who want the standalone command, add just the resolver instructions to an unmanaged installation:

```bash
python install.py --project /path/to/project --target claude --skills skills
# Or use --target codex instead.
```

Run `/eh-skills discover` (Claude) or `$eh-skills discover` (Codex). Use normal language or the [standalone prompt](../prompts/standalone/skills.md) without native installation. Review [provider instructions](../runtime/skills/eh-skills/references/providers.md), [evaluation](../runtime/skills/eh-skills/references/evaluation.md) and [security](../runtime/skills/eh-skills/references/security.md) only when needed. For an existing managed installation, preview a managed upgrade with the complete desired skill set; do not mix ownership.

## Workflow

1. Reuse known project facts, native abilities and installed skills. Identify a concrete gap, or stop.
2. With permission, query [Skills.sh](https://skills.sh/) or relevant official catalogs using generic keywords only. Maximum five candidates per gap, two finalists, three initial external skills. No background search.
3. Review full content, license, source commit, safety, compatibility and footprint; compare overlap. Recommend nothing when evidence is weak.
4. Stage the exact reviewed revision outside native discovery directories. Obtain explicit approval of exact files, digest, destination and any native metadata transformation. Prefer manual invocation.
5. Activate only approved content; record source commit, digest, destination and installed hashes if metadata writes are authorized. Test a bounded pilot and compare actual quality/cost. Propose consolidation or retirement only when useful.

## Vercel integration (preferred)

Use the reviewed, already installed [Vercel Skills CLI](https://github.com/vercel-labs/skills) for external package management. With network permission, use `skills find QUERY` and `skills add OWNER/REPO --list` for discovery. Stage a full immutable reviewed revision outside the project, and review license, content, activation policy, CLI version/config and global collisions. Stop the agent before installation.

```bash
python tools/skill_review.py review /path/to/staged/skill-name
python tools/skills_cli.py /path/to/staged/skill-name --project /path/to/project --target claude --sha256 REVIEWED_DIGEST --version EXACT_CLI_VERSION
```

Append `--apply` only after reviewing the plan and approving CLI execution. The wrapper delegates copying and lockfile management to Vercel, checks source and installed hashes, and refuses collisions. It never downloads the CLI. Its bounded text-only subset does not add manual-invocation metadata: approve potential implicit discovery, or choose the offline manual route. Keep the staged local source for restoration; the lockfile may reference it. Verify before reloading. For removal or update use the Vercel CLI after reviewing ownership, exact content and scope; no automatic upgrade. For richer skill formats, review every file and use the CLI manually at a verified commit with pre/post integrity checks.

## Legacy offline helper (compatibility only)

```bash
python tools/skill_review.py review /path/to/staged/skill-name
python tools/skill_review.py install /path/to/staged/skill-name --project /path/to/project --target claude --sha256 REVIEWED_DIGEST
```

The second command is for an explicitly approved snapshot only. The helper accepts a narrow subset: simple name/description frontmatter, UTF-8 Markdown/text resources and up to 24 files / 128 KiB. It rejects symlinks, hidden files, reserved names, unsupported paths, binary/executable payloads, changed digests and existing project skill paths; it adds manual invocation metadata and reports the final hashes. Review those exact metadata changes as well. Use clean trusted staging, no concurrent changes, and verify client support and global name collisions before activation. It does not contact providers, verify Git provenance or licensing, perform semantic security analysis, manage external CLI lockfiles or sandbox instructions. For unsupported skill formats, review and install manually or skip. The helper needs Python only when explicitly used.

Keep the Vercel lockfile intact when using the external CLI.

See [behavioral scenarios](../tests/SKILL_RESOLUTION_SCENARIOS.md). Offline tests do not demonstrate actual token savings or live agent behavior.
