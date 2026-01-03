#!/usr/bin/env python3
"""
Hook: Blocks parallel deploy-mcp calls.
Only ONE deploy operation at a time!

Type: PreToolUse
Matcher: mcp__deploy-mcp__
"""
import sys
import json
import os
import time

LOCK_FILE = os.path.expanduser("~/.claude/hooks/.deploy-hook-lock")


def main():
    try:
        input_data = json.load(sys.stdin)
    except:
        sys.exit(0)

    tool_name = input_data.get("tool_name", "")

    # Only check for deploy-mcp tools
    if not tool_name.startswith("mcp__deploy-mcp__"):
        sys.exit(0)

    # Check if lock exists and is recent (< 30 sec)
    if os.path.exists(LOCK_FILE):
        try:
            mtime = os.path.getmtime(LOCK_FILE)
            age = time.time() - mtime
            if age < 30:
                print(f"BLOCKED: Deploy operation already running ({int(age)}s ago).", file=sys.stderr)
                print("Wait for it to finish before starting a new one!", file=sys.stderr)
                sys.exit(1)
        except:
            pass

    # Create lock
    try:
        os.makedirs(os.path.dirname(LOCK_FILE), exist_ok=True)
        with open(LOCK_FILE, 'w') as f:
            f.write(str(os.getpid()))
    except:
        pass

    sys.exit(0)


if __name__ == "__main__":
    main()
