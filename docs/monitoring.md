# Usage monitoring and harness evaluation

LeanWeft separates **live session visibility** from **behavioral evaluation**. The status-line helper is a local display only; the paired benchmark runner remains the source of comparable task-level measurements.

## Claude Code status line (local, no API calls)

`tools/claude_statusline.py` reads the JSON payload that Claude Code sends to a configured `statusLine` command. It displays the model, estimated session cost, context-window percentage, token counts from the latest API response (fresh input, cache reads/writes and output), cache hit ratio when available, elapsed session time and a short session ID.

It uses only Python's standard library. It does not read `transcript_path`, store data, call a network service, or consume model tokens. The cost is Claude Code's estimate and may differ from the actual bill. The `last in/out` values describe the latest API response, not cumulative session totals. After compaction, usage can temporarily be unavailable.

### Configure for one project

For a managed Claude installation, preview `python tools/manage.py monitor --project <absolute-project> --target claude` from the trusted checkout. After approval repeat with `--apply`. The command refuses tracked or unignored local settings and conflicting status lines; review local Git exclude changes separately. Reload the client and verify actual display. The manual workflow below remains available.

1. Keep a trusted LeanWeft checkout available locally; note the absolute path to `tools/claude_statusline.py`.
2. Create or merge `.claude/settings.local.json` in the project. Preserve every existing setting and add only the `statusLine` property. Example for Windows (use your actual path):

```json
{
  "statusLine": {
    "type": "command",
    "command": "py -3 \"C:/dev/LeanWeft/tools/claude_statusline.py\"",
    "padding": 1
  }
}
```

For macOS/Linux, use `python3 "/absolute/path/LeanWeft/tools/claude_statusline.py"`.

3. If you created `settings.local.json` manually, ensure `.claude/settings.local.json` is ignored by Git. Do not commit personal settings or overwrite an existing `.claude/settings.json`.
4. Start or reload the Claude Code session. Run `/status` to inspect the active settings sources. If your VS Code surface does not render a terminal status line, use the integrated terminal with the Claude Code CLI or use OpenTelemetry below.

You can test the script without starting Claude Code:

```powershell
'{}' | py -3 tools/claude_statusline.py
```

The helper intentionally shows only the most recent API request's token breakdown. Use the paired runner for cumulative task totals.

## OpenTelemetry (optional, aggregate monitoring)

Claude Code has built-in OpenTelemetry export. It can report token usage by model, session, and (when detailed tool metadata is enabled) agent/skill. A collector/backend is required; LeanWeft does not install or operate one.

For a metrics-only setup, configure the variables in the shell environment that launches VS Code/Claude Code, or in your user-level Claude Code settings. Example for a local OTLP/HTTP collector:

```text
CLAUDE_CODE_ENABLE_TELEMETRY=1
OTEL_METRICS_EXPORTER=otlp
OTEL_LOGS_EXPORTER=none
OTEL_EXPORTER_OTLP_METRICS_PROTOCOL=http/protobuf
OTEL_EXPORTER_OTLP_METRICS_ENDPOINT=http://localhost:4318/v1/metrics
```

Start the collector first, then fully restart VS Code so the extension inherits the environment. Confirm the collector endpoint and inspect the `claude_code.token.usage` metric. Do not put telemetry exporter variables in project `.claude/settings.json` or `.claude/settings.local.json`; Claude Code ignores them there. Do not enable prompts, assistant responses, tool content or raw API bodies for routine usage monitoring.

### Skill-level attribution and privacy

The token counters can include skill/agent attributes when `OTEL_LOG_TOOL_DETAILS=1` is enabled. This also enables detailed tool metadata such as command and tool arguments in telemetry events. Treat that as potentially sensitive. Do not enable it on a shared or third-party collector without reviewing data handling, access, retention and redaction. Keep prompt/response/tool-content logging disabled. If this level of detail is not acceptable, use metrics without tool details and evaluate skills through isolated paired benchmark runs instead.

## Evaluate LeanWeft, not just token volume

Use the existing [paired benchmark protocol](../benchmarks/README.md), not the status line, to compare baseline vs. LeanWeft. Keep client version, model, reasoning mode, tools, permissions, fixture and task identical; use fresh sessions and record failed runs. Compare:

- input, output and cached tokens (do not double-count cached input);
- wall-clock duration and retries/interventions;
- independently evaluated acceptance and safety;
- total tokens per safe successful task, including failed attempts;
- quality regressions and structural growth.

A lower token count is not an improvement if correctness, security or task completion gets worse. Do not claim savings from static prompt size or a single run. The runner's native usage parser and CSV comparator already provide the paired evidence path; this monitoring addition does not replace or alter it.

## Data handling

The status-line helper is stateless and local. OpenTelemetry sends the selected metrics/events to the collector you configure; the destination, retention and access controls are your responsibility. Raw benchmark logs can contain sensitive content and should remain local, redacted and access-controlled.

References: [Claude Code status line](https://code.claude.com/docs/en/statusline) · [Claude Code monitoring](https://code.claude.com/docs/en/monitoring-usage) · [Claude Code settings](https://code.claude.com/docs/en/settings).
