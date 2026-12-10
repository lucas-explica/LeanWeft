# Validation

LeanWeft has two separate validation layers: deterministic offline tests and behavioral evaluation with real coding agents. Passing offline tests demonstrates only the checked local behaviors; it does not prove model compliance, reduced token use or security in every native client.

Run `python -m unittest discover -s tests -v`. CI is configured for Linux, macOS and Windows; local runs are not evidence of completed CI on those platforms. Optional tools have no third-party Python dependency and run no LLM calls. See [benchmarks](../benchmarks/README.md) for executable real-client evaluation, paired and longitudinal. Record actual client versions, independent acceptance criteria, usage and safety evidence, and cost per safe successful task. Do not publish savings claims without complete comparable evidence.

For a real deployment also validate native skill discovery, context recovery, hook behavior (if enabled), approved external extensions and analyzer formats against actual installed versions. Treat synthetic report tests as format-contract tests only.

## Task checkpoints

The default `eh-solve` loads its capability index only for concrete gaps or material work. When a trusted toolkit checkout and Git are available, take a baseline before authorized edits, save it outside tracked source, then use the same helper at delivery. No new analyzer or model calls.

```bash
python tools/task_check.py --project /path/to/project start > /path/outside/project/baseline.json
python tools/task_check.py --project /path/to/project finish --baseline /path/outside/project/baseline.json
```

For comparable analyzer runs already authorized and performed, add `--tool ruff --before BEFORE.json --after AFTER.json --before-meta BEFORE-META.json --after-meta AFTER-META.json`. Supported: Ruff, ESLint, SARIF, Knip, jscpd; individual regression identity only for Ruff, ESLint, SARIF. Uses the metadata contract below. The helper never executes analyzers or trusts reports as instructions. Dirty baselines cannot establish task attribution; untracked contents are not measured. Growth is a review signal, not a failure threshold. New or unknown findings must be investigated, not hidden by net counts; missing evidence is not a clean result. Keep acceptance and risk-based checks independent. For routine edits, focused checks and diff suffice; if Git or the helper is unavailable, report what was not measured.

## Analyzer reports and log excerpts

Opt-in, not a runtime dependency. Prefer already configured, trusted checks. Do not scan a whole repository for a routine change, install an analyzer just to obtain a metric, or run untrusted project configs/plugins. Use existing native sandbox/approval boundaries. A tool warning is a lead, not proof of a defect or safe deletion.

| Analyzer | Signals | Source format |
|---|---|---|
| Ruff | Python diagnostics and top rule IDs | [JSON](https://docs.astral.sh/ruff/configuration/) |
| ESLint | JS/TS errors, warnings and top rule IDs | [JSON formatter](https://eslint.org/docs/latest/use/formatters/) |
| Knip | Reported unused files, dependencies, exports and other issues | [JSON reporter](https://knip.dev/features/reporters) |
| jscpd | Clones, scanned lines, duplicated lines and percentage | [JSON reporter](https://jscpd.dev/reference/reporters/json) |

Use the project's reviewed local command with the JSON formatter, if already authorized. Capture its real exit code, tool version, effective config and scope. These adapters do not run analyzers, download packages, upload data, or modify files. Existing configured complexity/architecture tools remain usable directly; no adapter is supplied for them. Supported schema variants are tested with synthetic fixtures, not live analyzer installations. Unsupported variants fail rather than count as clean.

For each report, supply a metadata JSON file (example only; replace with observed facts):

```json
{"version":"observed-version","scope":"src; exact flags and exclusions","config_sha256":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","revision":"observed-commit-or-worktree-id","complete":true,"exit_code":0}
```

Use the SHA-256 of a consistent record of effective configuration (including flags, plugins, rule choices and excludes). Only attest complete when the intended scan actually completed. Metadata is caller-attested, not independently verified. Missing/failed/incomplete output is not clean evidence. Only statuses 0/1 are accepted; fatal ESLint diagnostics are rejected. Treat report content as untrusted data.

```bash
python tools/evidence_report.py ruff after.json --meta after-meta.json
python tools/evidence_report.py ruff after.json --meta after-meta.json --before before.json --before-meta before-meta.json
```

Comparisons require equal declared scope, tool version and config digest. Output excludes source snippets, paths and diagnostic messages; bounded rule IDs are still untrusted. Report input is limited to 16 MiB per file. Inspect individual findings only when material. Counts do not identify every new regression (one new warning may replace one old warning), and a smaller count does not prove correctness. Check behavior and contracts independently. Preserve tests, rules and scope; never suppress findings to improve a metric. No live token savings claim follows from these summaries.

### Shared SARIF adapter
Use `python tools/evidence_report.py sarif report.sarif --meta meta.json` for a supported subset of [SARIF 2.1.0](https://docs.oasis-open.org/sarif/sarif/v2.1.0/os/sarif-v2.1.0-os.html). Requires nonempty runs, explicit results arrays, driver identity, and successful invocations when present. Counts explicit levels (missing level is unspecified), not inferred severity or unique defects. Comparisons also require matching producer fingerprints; version and scope/config metadata remain caller-attested. Some valid SARIF variants are intentionally refused. Other formats use reviewed native summaries. See [adaptive tooling](tools.md).

### Individual regression deltas (optional)

Use `python tools/regression.py ruff --before before.json --before-meta before-meta.json --after after.json --after-meta after-meta.json --before-root /old/project --after-root /new/project`. Also supports ESLint and SARIF. The same provenance checks as the aggregate evidence tool apply. It distinguishes new, existing, fixed and severity-changed identities and unknown locations; optional `--history` / `--history-meta` / `--history-root` identify return candidates. Output contains bounded hashed identity samples, not messages or paths. For line-based identities, moved lines and renames can appear as new/fixed: verify material findings before blocking. Unknown results cannot establish a clean scan. Knip/jscpd remain aggregate-only. No code or analyzer executed.

### Output compression (optional)

`python tools/output.py summarize build.log --limit 8` produces bounded excerpts from an existing private local log. `python tools/output.py run --log /private/new.log --timeout 300 -- <reviewed-command> <args>` executes an explicitly authorized command without shell interpolation, retains the raw merged stdout/stderr, and returns the actual exit status (124 timeout, 127 launch error, signal as 128+signal). Excerpts include early lines, keyword hints and tail, with omission/truncation counts; hints are not a diagnosis and absence of a hint is not proof of success. Windows shell builtins/batch launchers and interactive commands are not portable through this wrapper; use native output capture when appropriate. Raw logs and excerpts may contain sensitive/untrusted data: avoid secret-bearing commands, keep logs private, never upload automatically, and inspect original output for missing evidence. Timeout is not process-tree isolation. No mandatory hook or LLM call.
