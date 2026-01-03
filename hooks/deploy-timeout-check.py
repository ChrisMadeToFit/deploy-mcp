#!/usr/bin/env python3
"""
Hook: Checks if deploy operation took too long (> 30 sec).
Warns and clears lock for retry if timeout occurred.

Type: PostToolUse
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

    # Check how long the operation took
    if os.path.exists(LOCK_FILE):
        try:
            mtime = os.path.getmtime(LOCK_FILE)
            duration = time.time() - mtime

            if duration > 30:
                print(f"WARNING: Deploy operation took {int(duration)} seconds!", file=sys.stderr)
                print("This may indicate a network problem.", file=sys.stderr)
                print("Try the action again.", file=sys.stderr)
                # Clear lock so next attempt can run
                os.remove(LOCK_FILE)
                sys.exit(1)
        except:
            pass

    # Clear lock after successful operation
    try:
        if os.path.exists(LOCK_FILE):
            os.remove(LOCK_FILE)
    except:
        pass

    sys.exit(0)


if __name__ == "__main__":
    main()
