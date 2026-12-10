# Quickstart — no installation required

Use only in workspaces where external materials and the requested actions are permitted. This mode needs no Python, plugin, MCP, custom agent or write access for metadata. Copy the first prompt once; then use the short commands below in the same conversation. If the session is lost, copy the first prompt again and provide the checkpoint if available. Do not upload workspace data or secrets elsewhere.

## Start from GitHub (optional)

```text
Use LeanWeft from https://github.com/lucas-explica/LeanWeft. I authorize read-only access to this public repository. Read BOOTSTRAP.md and follow it in the current project. Reuse an existing installation; otherwise use copy-only mode unless I request native setup. Do not install, change configuration or write memory without authorization. Ask for my goal if missing.
```

If network access is unavailable or denied, paste the offline prompt below or [BOOTSTRAP.md](../BOOTSTRAP.md). Do not retry access without a reason.

## Native installation through your agent

For an explicit project-local installation request, copy the installation prompt in the [README](../README.md), [Portuguese README](../README.pt-BR.md) or [Spanish README](../README.es.md). It authorizes only the default files, not extra dependencies or optional controls. See [maintenance](maintenance.md) for the managed workflow and manual alternatives.

## Starting from zero or clarifying a product
Copy the [standalone greenfield prompt](../prompts/greenfield.md) and add your idea instead of starting with repository discovery. It handles empty workspaces and existing-product features, with no installer, native agents or Python required. Use the standard flow below for an existing codebase.

## 1. Start / recover

```text
Act as my engineering copilot. Respect repository instructions and existing changes. First check git status if available, then inspect README, manifests, scripts, entrypoints and representative tests. Start with roughly 8–12 relevant files; expand only for a concrete question. Identify architecture, conventions, relevant checks and unknowns. If there is no application code, record it as an observation rather than inventing a stack or treating missing manifests as failures. If the next request is a new product, use the standalone greenfield prompt. If an existing .leanweft/PROJECT.md exists, reuse it and verify only stale or relevant facts. No production edits, installs, external calls, destructive commands or commits during discovery. Report up to 8 bullets with file evidence, test commands and blockers. Keep a compact project profile in this conversation; persist only if explicitly authorized. Record pre-existing check failures before edits when a safe baseline check is available. Stop discovery when evidence is sufficient for a safe next decision; do not scan for completeness. Stop after discovery.
For subsequent work: reuse existing code and evidence, prefer the smallest correct change, one writer, no speculative abstractions, duplicate sources of truth or broad scans. Inspect relevant existing implementations before adding new ones; justify material growth in files, layers or dependencies. No unsolicited cleanup. Classify risk; for simple tasks inspect/edit/check directly, for material risks reproduce and add a regression, review concurrency/security/data integrity where relevant. Use one read-only specialist only if available and beneficial; otherwise do the work yourself. Run safe focused checks; never hide failures or claim unrun checks passed. Avoid repeated failing commands; inspect first causal error. At each meaningful milestone keep a short checkpoint (goal, decisions, changed files, actual checks, blockers, next step) and verified reusable facts, not a diary. Do not write memory files unless authorized. Keep responses concise without sacrificing correctness.
```

## 2. Work — copy only what applies

| Situation | Prompt |
|---|---|
| Understand a bug | Investigate [symptom]. Reproduce safely, trace the affected flow, test the strongest hypothesis, cite file:line, propose minimal fix and regression. No edits. |
| Failed check | Diagnose [failure]. Inspect first causal error and relevant config/diff; distinguish environment from code. No edits or repeated identical runs. |
| Test first | Create focused regression tests for [behavior]. Existing fixtures; assert observable results and side effects. Prove RED if feasible. Tests only. |
| Fix | Fix [confirmed cause]. Smallest correct diff. Run regression and adjacent checks. Report actual results and residual risk. |
| Feature | Implement [requirement]. State acceptance criteria and invariants, reuse patterns, add tests, run checks. Avoid unrelated changes. |
| Full task | Solve [task]. Investigate, implement, validate; choose depth by risk. Stop for material ambiguity or unauthorized actions. |
| Review | Review current diff without edits. Focus on material bugs, authorization, concurrency and data integrity; at most five evidence-backed findings. |
| Resume | Rebuild context from checkpoint and current git diff. Verify stale facts. Do not repeat discovery. Identify next smallest useful step. |
| Finish | Validate acceptance criteria and final diff. Report exact checks run/pass/fail/not run, blockers and residual risks. No commit or push unless authorized. |

## 3. If time or context is limited

```text
Use the current evidence and diff. Stop broad exploration. Prioritize one material issue and a reproducible regression; use the smallest correct fix, run the focused check, and summarize remaining risks. Do not install tools, spawn optional agents, or modify unrelated code.
```

## 4. Recovery checkpoint

```text
Summarize the current task in at most 150 words: goal, confirmed facts with paths, decisions, changed paths, actual checks, blockers and next step. No secrets. Do not edit files. I will keep this for recovery.
```

More detailed standalone prompts: [prompt index](prompts.md). Installed workflow: [README.md](../README.md).
