# Native installation without running Python

Use a trusted local checkout. Review before copying; never overwrite an existing different file. `runtime/` is the canonical source. All paths below are relative to the target project. For Claude Code copy selected `runtime/skills/eh-*/SKILL.md` into `.claude/skills/eh-*/SKILL.md`, the runtime rule to `.claude/rules/eh-runtime.md` and optionally agents into `.claude/agents/`. For Codex copy the selected skill body and retain only `name` and `description` frontmatter, replace `$ARGUMENTS` with `[task supplied by user]`, and add sibling `agents/openai.yaml` with `policy:\n  allow_implicit_invocation: false` (actual newline and two spaces) for manual skills; omit for `eh-solve`. Copy the rule to `AGENTS.md` only if absent; propose a reviewed merge otherwise. Convert optional agents to standalone `.codex/agents/eh-*.toml` with `name`, `description`, `developer_instructions` strings; use native TOML escaping. No sandbox override; instructions forbid writes, shell, network, secrets and recursion. Parent permissions still apply. Do not assume they are enforced. Reload the client if needed. Use `setup/BOOTSTRAP.md` as a copy-only setup; no finalize required. No Python needed. The optional installer automates these exact transformations and refuses conflicts.

For the default engineering core, select `eh-solve`, `eh-discover`, `eh-architect`, `eh-plan`, `eh-init`, `eh-implement`, `eh-test`, `eh-review`, `eh-security`, `eh-deliver`, `eh-learn` and `eh-onboard`. For the lean profile select only `eh-solve`. Other skills and agents are opt-in. Do not automatically load the full toolkit documentation.

For optional `eh-skills`, copy its bundled `references/*.md` into the same skill directory on either platform. These are not permanent rules.

For all selected skills, also copy bundled `references/*.md` and `references/catalog.json` where present, particularly the router's capability index and lifecycle/navigation references and the optional tool resolver's catalog. Preserve the relative directory structure; do not load all references automatically. Managed lifecycle and optional native hooks are documented in [lifecycle](../docs/maintenance.md) and [native controls](../docs/configuration.md).

For standalone `eh-discover`, `eh-architect` or `eh-init` without `eh-solve`, also copy `runtime/skills/eh-solve/references/greenfield.md` beside each selected skill in its `references/` directory. If `eh-solve` is installed, reuse its reference instead.

Without `eh-solve`, also copy its `references/security.md` into `references/` of each selected architect, implement, review, deliver or security skill. With the router installed reuse its single copy.

For standalone `eh-onboard` without `eh-solve`, copy `runtime/skills/eh-solve/references/onboarding.md` into `eh-onboard/references/` on either platform. With the router installed, reuse its single copy.

For the optional legacy `eh-orchestrate` command, reuse `runtime/skills/eh-solve/references/` beside it when copying manually. Do not install both routers unless compatibility is necessary.
