#!/usr/bin/env python3
"""Toggle user-level token usage reporting instructions."""

from __future__ import annotations

import argparse
import os
from pathlib import Path


START = "<!-- token-usage-report:start -->"
END = "<!-- token-usage-report:end -->"

BLOCK = f"""{START}
## Token Usage Reporting

Token usage reporting is active for this user.

- At the end of every substantive final answer to a user prompt, append a compact usage footer only when real token or budget telemetry is available.
- Prefer exact current-turn telemetry when available: input/prompt tokens, output/completion tokens, total tokens, and remaining token budget.
- If only session, goal, or context-budget telemetry is available, label it precisely instead of calling it current-turn prompt usage.
- If telemetry is unavailable in the current runtime, do not append a usage footer. If the user explicitly asks why no footer appeared, explain that the host did not expose token usage telemetry.
- Do not estimate usage from character counts, word counts, logs, or file sizes.
- Do not append the footer when the user asks for raw output, exact text, code-only content, or another format where extra lines would corrupt the result.

Footer shape:

```text
Usage: prompt/input <n>, completion/output <n>, total <n>.
Remaining: <n> tokens.
```
{END}
"""


def codex_instruction_path(arg: str | None) -> Path:
    if arg:
        return Path(arg).expanduser() / "AGENTS.md"
    env_home = os.environ.get("CODEX_HOME")
    if env_home:
        return Path(env_home).expanduser() / "AGENTS.md"
    return Path.home() / ".codex" / "AGENTS.md"


def claude_instruction_path(arg: str | None) -> Path:
    if arg:
        return Path(arg).expanduser() / "CLAUDE.md"
    env_home = os.environ.get("CLAUDE_HOME")
    if env_home:
        return Path(env_home).expanduser() / "CLAUDE.md"
    return Path.home() / ".claude" / "CLAUDE.md"


def target_paths(target: str, codex_home: str | None, claude_home: str | None) -> list[tuple[str, Path]]:
    targets = ["codex", "claude"] if target == "both" else [target]
    paths: list[tuple[str, Path]] = []
    for item in targets:
        if item == "codex":
            paths.append(("codex", codex_instruction_path(codex_home)))
        elif item == "claude":
            paths.append(("claude", claude_instruction_path(claude_home)))
        else:
            raise SystemExit(f"Unsupported target: {item}")
    return paths


def split_existing(text: str) -> tuple[str, bool]:
    start = text.find(START)
    if start == -1:
        return text, False

    end = text.find(END, start)
    if end == -1:
        raise SystemExit(f"Found {START} without matching {END}")

    end += len(END)
    before = text[:start].rstrip()
    after = text[end:].lstrip()
    if before and after:
        return f"{before}\n\n{after}", True
    if before:
        return before + "\n", True
    if after:
        return after, True
    return "", True


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def activate(label: str, path: Path) -> None:
    text = path.read_text(encoding="utf-8") if path.exists() else ""
    clean, existed = split_existing(text)
    clean = clean.rstrip()
    next_text = f"{clean}\n\n{BLOCK}" if clean else BLOCK
    write_text(path, next_text)
    verb = "updated" if existed else "activated"
    print(f"token-usage-report {verb} for {label}: {path}")


def deactivate(label: str, path: Path) -> None:
    text = path.read_text(encoding="utf-8") if path.exists() else ""
    clean, existed = split_existing(text)
    if existed:
        write_text(path, clean)
        print(f"token-usage-report deactivated for {label}: {path}")
    else:
        print(f"token-usage-report already inactive for {label}: {path}")


def status(label: str, path: Path) -> None:
    text = path.read_text(encoding="utf-8") if path.exists() else ""
    active = START in text
    state = "active" if active else "inactive"
    print(f"token-usage-report {state} for {label}: {path}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["activate", "deactivate", "status"])
    parser.add_argument(
        "--target",
        choices=["codex", "claude", "both"],
        default="both",
        help="Instruction target to update. Defaults to both Codex and Claude.",
    )
    parser.add_argument("--codex-home", help="Override CODEX_HOME for testing or explicit user request.")
    parser.add_argument("--claude-home", help="Override Claude home for testing or explicit user request.")
    args = parser.parse_args()

    paths = target_paths(args.target, args.codex_home, args.claude_home)
    if args.command == "activate":
        for label, path in paths:
            activate(label, path)
    elif args.command == "deactivate":
        for label, path in paths:
            deactivate(label, path)
    else:
        for label, path in paths:
            status(label, path)


if __name__ == "__main__":
    main()
