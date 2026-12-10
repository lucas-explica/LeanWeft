# Contributing

Start with the problem, not the proposed feature. Explain the affected workflow, the evidence of a gap and why existing capabilities do not cover it. Keep changes focused and prefer existing tools over new implementations when they meet the requirements.

- Keep the default runtime small. Optional capabilities must remain optional.
- Preserve compatibility with Claude Code, Codex and copy-only use, or document a specific limitation.
- Add focused regression tests for behavior changes; run `python -m unittest discover -s tests -v` with Python 3.11+.
- Update the relevant guide and all three READMEs if the public interface changes. Keep release history in `CHANGELOG.md`, not the user guides.
- For external code or providers, document provenance, licensing, version, operational cost and the security boundary. Do not add unreviewed downloads or automatic configuration changes.
- Performance claims need comparable measurements and independent acceptance criteria. See [benchmarks](benchmarks/README.md).

Describe the checks actually run and any remaining limitations in the pull request. Keep private project data and credentials out of examples, fixtures and reports. Report vulnerabilities as described in [SECURITY.md](SECURITY.md).
