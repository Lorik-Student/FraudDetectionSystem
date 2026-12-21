#!/usr/bin/env python3
"""Pre-tool safety guard shared across AI coding agents.

Reads a hook payload JSON object from stdin and writes a strict
camelCase decision object to stdout for Antigravity hooks.json.
Uses Python stdlib only so it runs without extra dependencies.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys

DENY_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (
        re.compile(r"\brm\s+-[a-zA-Z]*r[a-zA-Z]*f[a-zA-Z]*\s+/(\s|$|\*)"),
        "Blocked destructive root filesystem delete.",
    ),
    (
        re.compile(r"\bgit\s+push\b.*(--force\b|-f\b).*\b(main|master)\b"),
        "Blocked force-push to main/master.",
    ),
]

ASK_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (
        re.compile(r"\bdocker\s+compose\b.*\bdown\b.*(\s-v\b|\s--volumes\b)"),
        "Confirm deleting Docker volumes (wipes local PostgreSQL data).",
    ),
    (
        re.compile(r"\b(DROP\s+DATABASE|DROP\s+TABLE|TRUNCATE\s+TABLE)\b", re.IGNORECASE),
        "Confirm destructive SQL command.",
    ),
]

GIT_COMMIT_RE = re.compile(
    r"\bgit\s+(?:(?:-[cC]|--git-dir|--work-tree)\s+\S+\s+|-[^\s]+\s+)*commit\b"
)
FORBIDDEN_STAGED_RE = re.compile(r"(^|/)(\.env|data/raw/.+)$")


def check_staged_files(cwd: str | None) -> str | None:
    try:
        res = subprocess.run(
            ["git", "diff", "--cached", "--name-only"],
            cwd=cwd or None,
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if res.returncode != 0:
        return None
    for line in res.stdout.splitlines():
        path = line.strip()
        if path and FORBIDDEN_STAGED_RE.search(path):
            return f"Blocked commit: forbidden file staged ({path})."
    return None


def extract_command(payload: dict) -> str:
    tool_call = payload.get("toolCall")
    if isinstance(tool_call, dict):
        args = tool_call.get("args")
        if isinstance(args, dict):
            cmd = args.get("CommandLine") or args.get("command") or ""
            if isinstance(cmd, str):
                return cmd
    tool_input = payload.get("tool_input")
    if isinstance(tool_input, dict):
        cmd = tool_input.get("command") or ""
        if isinstance(cmd, str):
            return cmd
    return ""


def decide(command: str, cwd: str | None = None) -> dict[str, str]:
    for pattern, reason in DENY_PATTERNS:
        if pattern.search(command):
            return {"decision": "deny", "reason": reason}
    for pattern, reason in ASK_PATTERNS:
        if pattern.search(command):
            return {"decision": "ask", "reason": reason}
    if GIT_COMMIT_RE.search(command):
        blocked = check_staged_files(cwd)
        if blocked:
            return {"decision": "deny", "reason": blocked}
    return {"decision": "allow"}


def main() -> int:
    raw = sys.stdin.read().strip()
    if not raw:
        print(json.dumps({"decision": "allow"}))
        return 0
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError:
        print(json.dumps({"decision": "allow"}))
        return 0
    if not isinstance(payload, dict):
        print(json.dumps({"decision": "allow"}))
        return 0
    cwd = payload.get("cwd") if isinstance(payload.get("cwd"), str) else None
    print(json.dumps(decide(extract_command(payload), cwd)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
