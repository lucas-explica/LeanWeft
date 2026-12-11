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

The optional manual skill is available as `/eh-onboard` or `$eh-onboard` when installed. Select `--skills onboard` for a standalone native installation or `--skills core onboard` for core plus the manual entry. For an existing managed installation use the [maintenance workflow](maintenance.md), preview the desired complete selection and review changes before applying. The default core remains 11 skills; `eh-solve` remains the sole automatic entry point. No dependencies, hooks, indexers or extra agents are required.

## What the developer receives

A brief in the requested language: purpose, architecture and one real flow, critical rules and risks, run/test commands, and the next safe contribution. Typically 350–650 words; at most 900. References point to actual code/config/tests. Routine details are retrieved by AI during the relevant task. Unknowns and unexecuted checks are explicit. Onboarding does not write files, install software, execute the application, or implement the first task. Any separate action must respect permissions and scope. Existing private project knowledge is not exported.

The [canonical procedure](../runtime/skills/eh-solve/references/onboarding.md) is loaded only on demand. See [behavioral scenarios](../tests/ONBOARDING_SCENARIOS.md) for real-client evaluation. Offline tests cover packaging and policy consistency, not human learning time, model compliance or token savings.
