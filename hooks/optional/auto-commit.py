#!/usr/bin/env python3
"""
Auto-commit hook for Claude Code
Runs on Stop event - commits changes if significant work was done (2+ files)

Type: Stop
Matcher: (none - runs on all stops)

This hook is OPTIONAL. Only use if you want automatic git commits.
"""
import json
import sys
import subprocess
import os
from datetime import datetime


def run_git(args, cwd):
    """Run git command and return output."""
    result = subprocess.run(
        ["git"] + args,
        capture_output=True,
        text=True,
        cwd=cwd
    )
    return result.returncode, result.stdout.strip(), result.stderr.strip()


def main():
    # Parse input
    try:
        input_data = json.load(sys.stdin)
    except:
        input_data = {}

    cwd = input_data.get("cwd", os.getcwd())

    # Check if git repo
    code, _, _ = run_git(["rev-parse", "--git-dir"], cwd)
    if code != 0:
        return 0  # Not a git repo

    # Get changed files
    code, status, _ = run_git(["status", "--porcelain"], cwd)
    if code != 0 or not status:
        return 0  # No changes

    lines = [l for l in status.split("\n") if l.strip()]
    changed_count = len(lines)

    # Only commit if 2+ files changed (avoid micro-commits)
    if changed_count < 2:
        return 0

    # Build commit message
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M")
    files_summary = "\n".join(f"  - {l[3:]}" for l in lines[:10])
    if changed_count > 10:
        files_summary += f"\n  ... and {changed_count - 10} more"

    message = f"""Claude Code: Auto-commit ({changed_count} files)

{files_summary}

Generated with Claude Code
Timestamp: {timestamp}"""

    # Stage and commit
    run_git(["add", "-A"], cwd)
    code, _, err = run_git(["commit", "-m", message], cwd)

    if code == 0:
        print(f"Auto-committed {changed_count} files")
    else:
        # Not an error - could be "nothing to commit"
        pass

    return 0


if __name__ == "__main__":
    sys.exit(main())
