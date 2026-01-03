#!/usr/bin/env python3
"""
Post-tool hook to:
1. Mark SCP as verified after rsync --dry-run is run
2. RESET verification after SCP upload is completed

This hook is OPTIONAL. Only use if you want rsync verification workflow.

Type: PostToolUse
Matcher: Bash
"""

import json
import sys
import os
import re

VERIFICATION_FILE = os.path.join(os.path.dirname(__file__), ".scp-verified")


def main():
    input_data = json.load(sys.stdin)
    tool_name = input_data.get("tool_name", "")
    tool_input = input_data.get("tool_input", {})

    if tool_name != "Bash":
        sys.exit(0)

    command = tool_input.get("command", "")

    # Check if this was a rsync --dry-run or verification command
    if re.search(r'rsync.*--dry-run', command, re.IGNORECASE) or \
       re.search(r'rsync.*-n\b', command, re.IGNORECASE):
        # Mark as verified
        os.makedirs(os.path.dirname(VERIFICATION_FILE), exist_ok=True)
        with open(VERIFICATION_FILE, 'w') as f:
            f.write("verified")
        print("SCP upload allowed after verification. Resets after upload.", file=sys.stderr)

    # RESET after SCP upload completes (not download)
    elif re.search(r'\bscp\b', command, re.IGNORECASE):
        # Check if it's an upload (local Windows path before remote)
        remote_match = re.search(r"['\"]?[\w.-]+@[\w.-]+:", command)
        if remote_match:
            remote_pos = remote_match.start()
            local_before_remote = re.search(r"['\"]?[A-Za-z]:[/\\]", command[:remote_pos])

            # Only reset if it's an upload (local path before remote)
            if local_before_remote and os.path.exists(VERIFICATION_FILE):
                os.remove(VERIFICATION_FILE)
                print("Verification RESET - next upload requires new --dry-run.", file=sys.stderr)

    sys.exit(0)


if __name__ == "__main__":
    main()
