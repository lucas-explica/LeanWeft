# LeanWeft

A lightweight, adaptive engineering harness for coding agents. Build and maintain software with less unnecessary context, code and tooling, without compromising correctness.

[Português](README.pt-BR.md) · [Español](README.es.md)

## Quickstart

Paste this into Claude Code or Codex:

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

The default native installation contains one skill, `eh-solve`. Additional skills, specialists, scanners, hooks and learning tools are optional. No model, application stack or external service is imposed.

## Native installation (optional)

| Client | Default skill | Project instructions |
|---|---|---|
| Claude Code | `/eh-solve` | `.claude/rules/eh-runtime.md` |
| Codex | `$eh-solve` | `AGENTS.md` |

For installation from a trusted local checkout, see [maintenance](docs/maintenance.md) (optional Python 3.11+) or [manual adapters](adapters/README.md) (no Python). Existing configuration is not silently overwritten. The managed installer supports preview, update and rollback. Actual activation depends on your client version.

## Documentation

| Guide | Topics |
|---|---|
| [Getting started](docs/getting-started.md) | Offline use and recovery |
| [Workflows](docs/workflows.md) · [Prompts](docs/prompts.md) | New products, changes, tests, review |
| [Efficiency](docs/efficiency.md) | Context, effort and complexity |
| [Reuse](docs/reuse.md) | Libraries, design and architecture |
| [Skills](docs/skills.md) · [Tools](docs/tools.md) | Selective discovery and adoption |
| [Learning](docs/learning.md) | Project knowledge and local observation |
| [Maintenance](docs/maintenance.md) · [Configuration](docs/configuration.md) | Installation, updates and optional hooks |
| [Validation](docs/validation.md) · [Benchmarks](benchmarks/README.md) | Evidence, quality and evaluation |

## Validation and security

Run `python -m unittest discover -s tests -v` from the repository root. Offline tests check local behavior; actual token savings and native-agent compliance require real-client evaluation. See the benchmark protocol for how to measure them. LeanWeft is not a sandbox; keep the client's permissions and isolation enabled. See [Security](SECURITY.md).

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Changes by release are recorded in the [changelog](CHANGELOG.md). [MIT license](LICENSE).
