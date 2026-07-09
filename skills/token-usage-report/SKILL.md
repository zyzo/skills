---
name: token-usage-report
description: Manage user-level token usage reporting toggles for Codex and Claude, and report available token usage telemetry after assistant outputs when active. Use when the user asks to activate, turn on, enable, deactivate, turn off, disable, check status for, or configure token/prompt/context usage reporting, remaining token budget, or usage footers for all future prompts in Codex, Claude, or both.
---

# Token Usage Report

## Overview

Manage per-user usage-reporting preferences by writing or removing a marked block in host-level instruction files:

- Codex: `${CODEX_HOME:-~/.codex}/AGENTS.md`
- Claude: `${CLAUDE_HOME:-~/.claude}/CLAUDE.md`

When active, future prompts loaded with that host's user-level instruction file should append a compact usage footer only when real token or budget telemetry is available.

Do not treat a normal token usage question as activation. Activate or deactivate only when the user explicitly asks for the behavior to persist across prompts.

## Toggle Commands

Use the bundled script for deterministic edits:

```bash
python3 <skill-dir>/scripts/toggle_token_usage_report.py activate --target both
python3 <skill-dir>/scripts/toggle_token_usage_report.py deactivate --target both
python3 <skill-dir>/scripts/toggle_token_usage_report.py status --target both
```

Targets are `codex`, `claude`, or `both`; the script defaults to `both`. If the user names one host, pass that host explicitly:

```bash
python3 <skill-dir>/scripts/toggle_token_usage_report.py activate --target claude
python3 <skill-dir>/scripts/toggle_token_usage_report.py deactivate --target codex
```

Use `--codex-home <path>` or `--claude-home <path>` only when the user explicitly wants a non-default home directory.

After activation, tell the user the preference is user-level and applies to new and future prompts loaded with the selected host instruction file. After deactivation, tell the user which selected host instruction files had the marked block removed.

## Output Rule

When the user-level toggle is active for the current host, add a short usage footer after the substantive final response only when real token or budget telemetry is available. Omit the footer when telemetry is unavailable, or when the user explicitly asks for a raw artifact, exact text, or a format where extra lines would corrupt the output.

Use this shape:

```text
Usage: prompt <n>, completion <n>, total <n>.
Remaining: <n> tokens.
```

Use the current host's exact field labels when they differ; for example Claude may expose `input` and `output` where another runtime exposes `prompt` and `completion`.

If only some fields are available, include only the available fields and label them precisely. Do not fill missing fields with estimates or repeated "not available" lines.

## Data Sources

Use the most precise source available in this order:

1. Response or API usage metadata that explicitly reports prompt/input, completion/output, total, cached, reasoning/thinking, or output tokens for the current turn.
2. Host/session/goal budget tools that report token usage and remaining budget. Label these as session, goal, or context usage if they are not the exact current-turn prompt/completion counts.
3. If no telemetry is available to the agent, do not append a usage footer. If the user explicitly asks why no footer appeared, explain that the current host did not expose usable token telemetry. Do not approximate from character counts, word counts, logs, or file sizes.

Do not create a goal, run expensive diagnostics, or make an extra user-visible turn only to obtain usage. If a lightweight current-usage tool is already available, call it near the end of the turn before the final answer.

## Activation State

The user-level state is active for a host when its instruction file contains the marker:

```text
<!-- token-usage-report:start -->
```

It is inactive when that marker is absent.

Do not edit repo-local `AGENTS.md`, `CLAUDE.md`, or project instructions for this preference unless the user explicitly asks for project-scoped behavior. This behavior is per user, not per repository.

## Formatting

Keep the usage footer terse and in the same language as the main response when practical. Do not let the footer dominate the answer.

For exact current-turn usage:

```text
Usage: prompt 1,248, completion 311, total 1,559.
Remaining: 126,441 tokens.
```

For goal/context budget only:

```text
Usage: current-turn token telemetry unavailable; goal used 8,120 tokens.
Remaining: goal budget 41,880 tokens.
```

When telemetry is unavailable, omit the footer entirely.
