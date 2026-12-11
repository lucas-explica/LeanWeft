# AI-native developer onboarding

Minimum viable onboarding is a short, code-grounded handoff for a human who will use AI to contribute. The objective is not exhaustive documentation or memorization; it is the shortest safe route to a meaningful first contribution. The target is 5 minutes or less when possible, with 10 minutes as the maximum orientation budget. Setup, actual implementation and external blockers are measured separately. This target is not a proven benchmark result.

## Use it

In a project using the default core or lean profile, ask in natural language or use the default router (`/eh-solve` in Claude Code; `$eh-solve` in Codex):

```text
Onboard me in 5–10 minutes so I can start contributing with AI.
```

For a time-limited technical challenge or an assigned first task:

```text
Onboard me for this technical challenge in 5 minutes. Read its requirements first, respect its AI/tool restrictions, and explain only the code and invariants I need. Do not implement the solution.
```

No installation? Copy the [standalone prompt](../prompts/standalone/onboard.md), or use the short [quick prompt](../prompts/quick/onboard.md) with an existing session. The copy-only bootstrap also supports a short onboarding brief.

The default core includes the manual skill `/eh-onboard` or `$eh-onboard`. Select `--skills onboard` for a standalone native installation. Lean keeps the router-only entry. For older managed installations with no recorded profile preference, `doctor` and `upgrade` report a `suggested_core_selection` that preserves existing extras. Preview `upgrade --skills core` (include any desired extra managed skills) or explicitly add `onboard` to your existing exact selection, then approve and apply using the [maintenance workflow](maintenance.md). A recorded core profile follows future core changes through the normal upgrade preview. The core includes 12 skills; `eh-solve` remains the sole automatic entry point. No dependencies, hooks, indexers or extra agents are required.

## Output and reuse

Use `/eh-onboard` for the brief and an offer to save it, `/eh-onboard quick` for chat only, `/eh-onboard save` to create or update the guide, and `/eh-onboard refresh` to verify and update only stale or missing material. In Codex use `$eh-onboard`; natural language works with the router or copy-only prompts. A request to save or refresh is scoped to the guide; native permissions and challenge rules still apply. If writing is already authorized, do not ask again. If writing is blocked, show the full brief in chat and report the blocker.

The guide lives at the existing onboarding documentation path, otherwise `docs/ONBOARDING.md` (if `docs/` exists) or root `ONBOARDING.md`. It is a shared human-facing document, not a plan, private memory or automatically loaded agent instruction. Subsequent onboarding starts from that guide and checks only relevant stale facts or gaps. The agent does not enter plan mode or use a Claude plan file as a substitute. A successful save returns the actual path and a short summary, not the entire brief again.

## What the developer receives

A brief in the requested language: purpose, architecture and one real flow, critical rules and risks, run/test commands, and the next safe contribution. Typically 350–650 words; at most 900. References point to actual code/config/tests. Routine details are retrieved by AI during the relevant task. Unknowns and unexecuted checks are explicit. Discovery is read-only. The only onboarding write is the authorized Markdown guide; no installs, application execution, implementation, commits or harness memory writes. Existing private project knowledge is not exported.

The [canonical procedure](../runtime/skills/eh-solve/references/onboarding.md) is loaded only on demand. See [behavioral scenarios](../tests/ONBOARDING_SCENARIOS.md) for real-client evaluation. Offline tests cover packaging and policy consistency, not human learning time, model compliance or token savings.
