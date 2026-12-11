# LeanWeft

A lightweight, adaptive engineering harness for coding agents. Build and maintain software with less unnecessary context, code and tooling, without compromising correctness.

[Português](README.pt-BR.md) · [Español](README.es.md)

## Quickstart

Paste this into Claude Code, Codex, Antigravity or another coding agent:

```text
Use LeanWeft from https://github.com/lucas-explica/LeanWeft. I authorize read-only access to this public repository. Read BOOTSTRAP.md and follow it in the current project. Reuse an existing installation; otherwise use copy-only mode unless I request native setup. Do not install, change configuration or write memory without authorization. Ask for my goal if missing.
```

Then describe your task. If the agent cannot access GitHub, paste the contents of [BOOTSTRAP.md](BOOTSTRAP.md) instead. No Python, Node.js or additional services are required for copy-only use.

## How it works

LeanWeft adapts the workflow to the task and its risk. A small fix should not require the same process as a new product or a change to a critical system.

- Clarify only what blocks the next safe decision.
- Reuse existing code, libraries and tools before introducing new ones.
- Load specialized instructions only when needed.
- Validate the affected behavior and contracts, not just the generated code.
- Learn from verified results when persistence is authorized.

The default Claude/Codex installation includes 12 engineering skills, including manual `eh-onboard`, with `eh-solve` as the sole automatic entry point. Product, architecture, implementation, testing, security and delivery instructions are loaded as needed. Choose `--skills lean` for a router-only install or `--skills all` for all capabilities. Specialists, scanners, hooks and learning tools are optional. Lean bundles missing core stages as on-demand references; native features are optional and must meet the same evidence gates. No model, application stack or external service is imposed.

Ask in natural language to find or configure engineering capabilities. The router includes skill and tool resolution guidance on demand; no extra skill selection is required. The agent checks existing skills and tools first and handles approved steps when supported; external access, installation and execution still require authorization. No external tool is installed by default.

## Developer onboarding

New to a codebase or starting a technical challenge? Ask: `Use LeanWeft to onboard me in 5–10 minutes.` Core also provides `/eh-onboard` (Claude) or `$eh-onboard` (Codex). Get the minimum context to contribute with AI, not a full codebase course. Older managed installs may need to explicitly select core; see [onboarding](docs/onboarding.md).

## Native installation (optional)

### Let your agent install it

Paste this into Claude Code, Codex or Antigravity from the project directory:

```text
Install LeanWeft in my current project from https://github.com/lucas-explica/LeanWeft. I authorize reading this public repository and adding the default project-local harness files. Read BOOTSTRAP.md and docs/maintenance.md at the same revision; detect the client and reuse a healthy installation. For a new installation, review the source and preview the managed core install from a checkout outside my project, then apply if it only adds the expected files. If Python is unavailable, use adapters/README.md; do not install Python. Preserve existing settings and user changes; ask only for conflicts or additional permissions. No extra skills, dependencies, hooks, learning memory, global changes or commits. Verify the installation, tell me if a reload is needed, and ask for my goal.
```

This is an explicit request to install, not just use the copy-only workflow. Native client permission prompts still apply. An existing installation that needs repair or upgrade requires a separate review.


| Client | Default skill | Project instructions |
|---|---|---|
| Claude Code | `/eh-solve` | `.claude/rules/eh-runtime.md` |
| Codex | `$eh-solve` | `AGENTS.md` |
| Antigravity (experimental, lean profile) | `eh-solve` via skill or prompt | `AGENTS.md` |

For installation from a trusted local checkout, see [maintenance](docs/maintenance.md) (optional Python 3.11+) or [manual adapters](adapters/README.md) (no Python). Existing configuration is not silently overwritten. The managed installer supports preview, update and rollback. Actual activation depends on your client version.

## Maintain an existing installation

Paste into your coding agent:

```text
Maintain LeanWeft in my current project. I authorize read-only access to https://github.com/lucas-explica/LeanWeft. Read MAINTENANCE.md and follow it. Diagnose first, ask before downloads or writes, preserve my existing configuration and selection, and ask which operation I want if unspecified.
```

See [maintenance bootstrap](MAINTENANCE.md) for upgrade, rollback, recovery and optional monitoring.

## Documentation

| Guide | Topics |
| [Monitoring](docs/monitoring.md) | Aggregate usage monitoring and harness evaluation |
|---|---|
| [Application security](docs/security.md) | Threats, audit and remediation |
| [Getting started](docs/getting-started.md) | Offline use and recovery |
| [Workflows](docs/workflows.md) · [Prompts](docs/prompts.md) | New products, changes, tests, review |
| [Efficiency](docs/efficiency.md) | Context, effort and complexity |
| [Reuse](docs/reuse.md) | Libraries, design and architecture |
| [Skills](docs/skills.md) · [Tools](docs/tools.md) | Selective discovery and adoption |
| [Learning](docs/learning.md) | Project knowledge and local observation |
| [Maintenance](docs/maintenance.md) · [Configuration](docs/configuration.md) | Installation, updates and optional hooks |
| [Validation](docs/validation.md) · [Benchmarks](benchmarks/README.md) | Evidence, quality and evaluation |
| [Usage monitoring](docs/monitoring.md) | Live session visibility, OpenTelemetry and paired evaluation |

## Validation and security

Run `python -m unittest discover -s tests -v` from the repository root. Offline tests check local behavior; actual token savings and native-agent compliance require real-client evaluation. See the benchmark protocol for how to measure them. LeanWeft is not a sandbox; keep the client's permissions and isolation enabled. See [Security](SECURITY.md).

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Changes by release are recorded in the [changelog](CHANGELOG.md). [MIT license](LICENSE).
