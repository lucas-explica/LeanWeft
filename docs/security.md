# Application security

`eh-security assess|design|audit|fix|harden [scope]` is included in the engineering core. The router reads the [security procedure](../runtime/skills/eh-solve/references/security.md) for material security surfaces even in the lean profile. Assess and audit are read-only by default. Fix and harden require approved edit scope. A trivial change needs no extra scan unless its risk justifies one.

Use the existing project's security checks, then native tools and only then a reviewed analyzer for a gap. The [tool resolver](tools.md) can shortlist dependency, code, secret, container or dynamic analysis candidates; it never installs or executes them. Use a safe local test target for dynamic checks; no production scanning or external uploads without specific authorization. Verify scanner version and rules, use redacted evidence, compare like-for-like reports through [validation](validation.md). Security checks can be added to CI after review; instructions alone cannot enforce a build gate.

For a material release, report what was checked, confirmed findings, remediation evidence, open risk and missing verification. Do not recommend delivery with an unresolved critical vulnerability or newly introduced material security regression. High risks need remediation or documented authorized acceptance. No scan guarantees the absence of vulnerabilities. See the [repository security policy](../SECURITY.md) for harness and disclosure matters.

The [synthetic order fixture](../benchmarks/fixtures/security-case.json) and its independent evaluator test tenant isolation and server-owned price calculation. Use the existing benchmark runner in a disposable environment; this is not a general application security certification.
