#!/usr/bin/env python3
"""Write pet status to pet_status.json. Called by Claude Code hooks.

Usage:
    python hook_writer.py --status=<STATUS> [--tool=<TOOL_NAME>]

Status values: idle, thinking, coding, executing, searching, error
Tool names are mapped to the appropriate status category.
"""
import argparse
import json
import os
import sys
from datetime import datetime, timezone

# Tool name to status mapping
TOOL_STATUS_MAP = {
    "Read": "searching",
    "Glob": "searching",
    "Grep": "searching",
    "Edit": "coding",
    "Write": "coding",
    "Bash": "executing",
    "TaskCreate": "thinking",
    "TaskUpdate": "thinking",
    "TaskGet": "thinking",
    "TaskList": "thinking",
    "Agent": "thinking",
    "AskUserQuestion": "thinking",
    "EnterPlanMode": "thinking",
    "ExitPlanMode": "thinking",
    "WebFetch": "searching",
    "WebSearch": "searching",
    "Skill": "thinking",
    "code-simplifier": "coding",
    "gstack": "thinking",
}


def get_status_file():
    """Get path to pet_status.json."""
    script_dir = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(os.path.dirname(script_dir), ".claude", "pet_status.json")


def read_existing(filepath):
    """Read existing status file, return dict or None."""
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return None


def main():
    parser = argparse.ArgumentParser(description="Write Claude Code pet status")
    parser.add_argument("--status", type=str, required=True,
                        help="Status: idle, thinking, coding, executing, searching, error")
    parser.add_argument("--tool", type=str, default=None,
                        help="Tool name (maps to status category)")
    args = parser.parse_args()

    # Determine actual status
    status = args.status
    if status == "running" and args.tool:
        status = TOOL_STATUS_MAP.get(args.tool, "coding")

    # Read existing count
    existing = read_existing(get_status_file())
    count = 1
    if existing and existing.get("status") == status:
        count = existing.get("count", 0) + 1

    data = {
        "status": status,
        "tool": args.tool,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "count": count,
    }

    filepath = get_status_file()
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False)

    print(f"Pet status written: {status} (tool={args.tool}, count={count})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
