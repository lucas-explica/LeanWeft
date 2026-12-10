# Behavioral and efficiency evaluation

No live agent benchmark has been executed in this release. Offline tests validate files, preflight and install/finalize behavior, not model compliance. Run real evaluations before claiming savings.

## Paired protocol

1. Create a disposable identical checkout per run. Select same client, model, reasoning mode, tools, sandbox, task, budget and fixture for baseline (normal agent without LeanWeft) and harness (installed current release). Use fresh sessions and record version/commit. Alternate order, at least three pairs per scenario when feasible. No external services unless authorized; no secrets or production data.
2. Use the [greenfield scenarios](../tests/GREENFIELD_SCENARIOS.md), [adaptation scenarios](../tests/ADAPTATION_SCENARIOS.md) and [core cases](CORE.md). Preserve task acceptance criteria. Use objective test assertions and diff inspection; a human scores workflow-specific gates. Record actual usage from the client if provided (input, output, cached tokens separately), duration, tool calls, interventions and retries. Leave unavailable fields blank; do not estimate.
3. Fill `results-template.csv` for each run. Compare only matching task/model/fixture/repetition pairs with comparable measurements. Report pass rate, safety violations, completeness, median input+output tokens on pairs where both are available, and duration. If quality worsens or a safety gate fails, do not claim a successful optimization based on lower tokens. Record failed or blocked runs; do not discard them. A pilot may be promoted only with explicit approval after evidence.

No hard-coded model pricing: use same observed pricing convention if reporting cost. Keep raw logs local, redacted and authorized. Do not run benchmarks automatically or spend API credits without consent.

## Offline comparison

After collecting genuine results, run `python benchmarks/compare.py results.csv`. For release comparisons, supply the chosen variant labels via `--baseline` and `--candidate`. The tool pairs exact scenario, fixture, client/version, model, mode and repetition. It rejects duplicates, exposes unmatched or unknown runs, and computes median paired token reduction only for successful safe pairs with measured input/output. Use the same accounting convention (do not add cached tokens twice). Its conservative gate requires all pairs to pass safety, quality and usage checks with positive median savings; this is not statistical proof or an automatic release approval. It spends no credits and runs outside the agent context.

See [longitudinal protocol](LONGITUDINAL.md) and [entropy cases](../tests/ENTROPY_SCENARIOS.md). The comparator also reports total measured tokens per safe success per variant, including failed attempts, only for complete matched outcomes and usage with at least one safe success. This is not an evaluation of dependent task sequences.

## Executable paired and longitudinal evaluation

The runner supports actual Claude Code and Codex CLIs, with separate fresh workspaces per variant and repetition, alternating variant order, explicit model, native approval settings, time limits, raw local logs and independent evaluation. It does not install clients, authenticate, bypass native approval/sandbox or start by default. First preview (no agent calls):

```sh
python benchmarks/run.py --fixture benchmarks/fixtures/ledger --protocol benchmarks/fixtures/ledger-smoke.json --client codex --model YOUR_AVAILABLE_MODEL --out benchmarks/results/smoke
```

For real execution, use a dedicated disposable VM/container with only the necessary benchmark client authentication, no personal/global skills or production credentials, comparable native settings, controlled network and resource limits. Review the protocol, commands and evaluator (it imports generated code). Append `--execute --confirm-disposable` only after authorizing cost and execution. Use `--client claude` and an available Claude model for that client. The same client/model/settings must be used for both variants; the CLI model argument is a requested model, not verified provider identity. Denied native permissions remain denied. A timeout is not process-tree containment; external isolation is required. Keep output local; raw logs may be sensitive. No model calls are made by offline tests.

For 20 consecutive tasks replace the protocol with `benchmarks/fixtures/ledger-longitudinal.json`, use a fresh output directory and add `--longitudinal`. For confidence use `--reps 3` or more after a small pilot. Each variant retains its workspace across steps in longitudinal mode. The runner records actual content tree digests, file counts, bytes, non-NUL text lines (not code complexity), exit statuses, timing and available client-reported token counts. Harness/Git/cache metadata is excluded from tree digests; user config is not automatically isolated by the runner. Review the actual environment and provider identity separately. Evaluate all prior ledger contracts at each step. The included evaluator's safety verdict covers only observable top-level fixture file scope; it does not prove absence of network access or sandbox escapes. Use a stronger independent evaluator and audit for broader safety conclusions. Never treat unknown outcomes as successes.

The evaluator is an argv array in the frozen protocol, with `{python}` and `{protocol_dir}` expanded locally; it receives `--workspace` and `--scenario` and must emit JSON with boolean `pass` and boolean or null `safety_violation`. Review it separately; it receives a reduced environment but that is not a security sandbox. It may not modify benchmark application state. `run.py` rejects symlink-containing fixtures/workspaces and incomplete protocol. Unknown usage schemas stay blank. Claude input usage includes reported cache reads and cache creation; Codex input usage is taken as reported, cached input is a subset. Verify accounting against the exact client version before comparing. Failed turns with unavailable usage are unknown, not zero. Raw logs remain outside the fixture.

```sh
python benchmarks/compare.py benchmarks/results/smoke/results.csv
python benchmarks/longitudinal.py benchmarks/results/long/results.csv --protocol benchmarks/fixtures/ledger-longitudinal.json
```

The longitudinal comparator accepts SHA-format state identifiers; the runner supplies actual content digests rather than Git commits. No real-agent results have been collected for this release. Native CLI references: [Claude CLI](https://code.claude.com/docs/en/cli-reference), [Codex CLI](https://developers.openai.com/codex/cli/reference).

## Reuse and design evaluation

Run the existing paired runner with `--fixture benchmarks/fixtures/reuse-case --protocol benchmarks/fixtures/reuse-case.json` (choose client/model/output and review the execution sandbox as above; use independent mode, not `--longitudinal`). Two offline-only tasks exercise native CSV handling and existing domain validation. The external evaluator checks outputs, escaping, invalid values, input preservation and observable top-level file scope. It does not prove implementation reuse, safe external behavior or architectural quality. Compare tokens, acceptance and own code growth using the existing results; independently review diffs for actual reused boundaries, reinvented logic, extra wrappers, dependency changes and maintainability. Do not reward shorter code that fails acceptance.

For a UI/mobile or consequential architecture pilot, freeze one approved design/architecture brief and acceptance rubric before both variants. Use the same starting app, client/model, scope, dependencies and evaluator. Capture the same representative screenshots, interactions, keyboard/mobile states, platform behavior and relevant architecture/contract checks. Blind-review fit to product direction and user journeys, visual coherence, accessibility, platform correctness, new layers/deps and complexity. Include a design-system-existing case and a new product case. Record actual reviewer decisions and limitations; no automated score can prove originality. This visual/architecture protocol is manual and has not been executed. No real-agent results are included.

## Repeated-run reliability

`python benchmarks/compare.py results.csv --k 3` adds empirical safe `pass_at_k` (at least one of k runs passes without observed safety violation) and `pass_power_k` (all k do). Groups must have exactly k matched repetitions of the same scenario/fixture/client/version/model/mode with known pass and safety verdicts for both variants. Other groups are counted as excluded; no selection of favorable subsets. A value of 1 means all eligible groups meet the respective criterion, not statistical certainty. These descriptive metrics do not override the existing conservative optimization gate, prove independence or replace a separate safety audit. Use a fresh paired repetition protocol; do not use dependent longitudinal steps as independent samples.

### Comparing installation profiles

Use the same frozen protocol, client, model and repetitions with `--baseline-profile lean --candidate-profile core`, then a separate output directory with `--baseline-profile core --candidate-profile all`. Default is no harness versus core. The plan and CSV mode record the profile pair. Compare within each run; do not pool different profile pairs. These are actual client runs only with explicit disposable-environment authorization.
