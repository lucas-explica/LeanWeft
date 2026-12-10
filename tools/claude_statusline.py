#!/usr/bin/env python3
"""LeanWeft's zero-network Claude Code status line (stdlib only).

Reads the documented Claude Code statusLine JSON payload from stdin. It does
not read transcript files, persist data, invoke tools, or make network calls.
"""
import json
import math
import sys

MAX_INPUT = 1024 * 1024


def number(value):
    if type(value) is int:
        return value if 0 <= value <= 10**18 else None
    if type(value) is float and math.isfinite(value) and value >= 0:
        return value
    return None


def compact(value):
    value = int(value)
    if value >= 1_000_000:
        return f"{value / 1_000_000:.1f}m"
    if value >= 10_000:
        return f"{value / 1_000:.0f}k"
    if value >= 1_000:
        return f"{value / 1_000:.1f}k"
    return str(value)


def duration(milliseconds):
    seconds = int(milliseconds // 1000)
    if seconds >= 3600:
        return f"{seconds // 3600}h{(seconds % 3600) // 60:02d}m"
    if seconds >= 60:
        return f"{seconds // 60}m{seconds % 60:02d}s"
    return f"{seconds}s"


def render(payload):
    if not isinstance(payload, dict):
        return "LeanWeft | usage unavailable"

    model = payload.get("model")
    model = model.get("display_name") if isinstance(model, dict) else None
    parts = [f"[{model[:24]}]" if isinstance(model, str) and model else "[Claude]"]

    cost = payload.get("cost")
    cost = number(cost.get("total_cost_usd")) if isinstance(cost, dict) else None
    if cost is not None:
        parts.append(f"${cost:.2f} est.")

    context = payload.get("context_window")
    if isinstance(context, dict):
        pct = number(context.get("used_percentage"))
        if pct is not None:
            parts.append(f"ctx {pct:.0f}%")
        usage = context.get("current_usage")
        if isinstance(usage, dict):
            fresh = number(usage.get("input_tokens"))
            read = number(usage.get("cache_read_input_tokens"))
            write = number(usage.get("cache_creation_input_tokens"))
            output = number(usage.get("output_tokens"))
            if any(v is not None for v in (fresh, read, write, output)):
                fresh, read, write, output = (v or 0 for v in (fresh, read, write, output))
                input_total = fresh + read + write
                cache = []
                if read:
                    cache.append(f"r{compact(read)}")
                if write:
                    cache.append(f"w{compact(write)}")
                label = f"last in {compact(input_total)}"
                if cache:
                    label += f" (cache {'/'.join(cache)})"
                label += f" out {compact(output)}"
                parts.append(label)

    if isinstance(payload.get("prompt_cache"), dict):
        hit = number(payload["prompt_cache"].get("hit_ratio"))
        if hit is not None:
            parts.append(f"cache-hit {hit * 100:.0f}%")

    if isinstance(payload.get("cost"), dict):
        elapsed = number(payload["cost"].get("total_duration_ms"))
        if elapsed is not None:
            parts.append(duration(elapsed))

    session = payload.get("session_id")
    if isinstance(session, str) and session:
        parts.append(f"#{session[:8]}")
    return " | ".join(parts)


def main():
    try:
        raw = sys.stdin.buffer.read(MAX_INPUT + 1)
        if len(raw) > MAX_INPUT:
            raise ValueError("oversized input")
        payload = json.loads(raw)
        print(render(payload))
    except (ValueError, UnicodeError, TypeError, RecursionError):
        # A status-line failure must never interrupt the coding session.
        print("LeanWeft | usage unavailable")


if __name__ == "__main__":
    main()
