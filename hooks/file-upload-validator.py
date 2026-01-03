#!/usr/bin/env python3
"""
File Upload Validator Hook for Claude Code
Enforces use of Deploy MCP for all file uploads.

Rules:
1. FTP uploads are BLOCKED - must use Deploy MCP
2. SSH commands that look like uploads are BLOCKED
3. SCP uploads via Bash are BLOCKED - must use Deploy MCP
4. Deploy MCP handles secure upload workflow with mandatory comparison
5. FALLBACK: If .deploy_fallback flag exists (max 5 min old), SSH allowed

To enable SSH fallback after Deploy timeout:
  Create file: ~/.claude/.deploy_fallback

Type: PreToolUse
Matcher: Bash, mcp__ftp-server__upload-file, mcp__ssh-mcp__exec
"""

import json
import sys
import os
import re
import time

FALLBACK_FLAG = os.path.expanduser("~/.claude/.deploy_fallback")
FALLBACK_MAX_AGE = 300  # 5 minutes


def check_fallback_allowed():
    """Check if SSH fallback is allowed (flag file exists and is recent)."""
    if os.path.exists(FALLBACK_FLAG):
        file_age = time.time() - os.path.getmtime(FALLBACK_FLAG)
        if file_age < FALLBACK_MAX_AGE:
            return True
        else:
            # Flag expired, delete it
            try:
                os.remove(FALLBACK_FLAG)
            except:
                pass
    return False


def consume_fallback_flag():
    """Delete the fallback flag after use."""
    try:
        if os.path.exists(FALLBACK_FLAG):
            os.remove(FALLBACK_FLAG)
    except:
        pass


def check_ftp_upload(tool_name):
    """Block FTP uploads - must use Deploy MCP."""
    if "ftp" in tool_name.lower() and "upload" in tool_name.lower():
        return True, """BLOCKED: FTP upload is not allowed!

Use Deploy MCP instead:
1. deploy_sync("filename.php")
2. deploy_upload("filename.php")"""
    return False, None


def check_ssh_upload(tool_input):
    """Block SSH commands that look like file uploads."""
    command = tool_input.get("command", "")

    upload_patterns = [
        r"cat\s*>\s*/",
        r"tee\s+/",
        r"echo.*>\s*/",
    ]

    for pattern in upload_patterns:
        if re.search(pattern, command):
            return True, """BLOCKED: SSH upload command detected!

Use Deploy MCP instead:
1. deploy_sync("filename.php")
2. deploy_upload("filename.php")"""

    return False, None


def check_scp_upload(tool_input):
    """
    Block ALL SCP uploads via Bash - must use Deploy MCP instead.
    Downloads are still allowed.
    """
    command = tool_input.get("command", "")

    # Check if this is an SCP command
    if not re.search(r'\bscp\b', command, re.IGNORECASE):
        return False, None

    # Remove -i option to avoid false positives from SSH key path
    command_without_key = re.sub(r"-i\s+['\"]?[^'\"\s]+['\"]?\s*", "", command)

    # Find remote path (user@host:)
    remote_match = re.search(r"['\"]?[\w.-]+@[\w.-]+:", command_without_key)
    if not remote_match:
        return False, None

    remote_pos = remote_match.start()

    # Look for Windows path before remote = upload
    local_before_match = re.search(r"['\"]([A-Za-z]:[/\\][^'\"]+)['\"]", command_without_key[:remote_pos])
    if not local_before_match:
        local_before_match = re.search(r"([A-Za-z]:[/\\][^\s'\"]+)", command_without_key[:remote_pos])

    if not local_before_match:
        # It's a download - always allowed
        return False, None

    # This is an upload - BLOCK and require Deploy MCP
    local_file = local_before_match.group(1)
    filename = os.path.basename(local_file)

    return True, f"""BLOCKED: Direct SCP upload is not allowed!

File: {local_file}

Use Deploy MCP instead (ensures comparison before upload):

1. Sync file (downloads server version and compares):
   deploy_sync("{local_file}")

2. Upload (after sync):
   deploy_upload("{local_file}")"""


def main():
    input_data = json.load(sys.stdin)
    tool_name = input_data.get("tool_name", "")
    tool_input = input_data.get("tool_input", {})

    # Check for fallback mode (Deploy MCP failed/timed out)
    fallback_mode = check_fallback_allowed()

    # Check 1: FTP uploads - ALWAYS BLOCKED (no fallback)
    blocked, message = check_ftp_upload(tool_name)
    if blocked:
        print(message, file=sys.stderr)
        sys.exit(2)

    # Check 2: SSH uploads - BLOCKED unless fallback mode
    if "ssh" in tool_name.lower():
        blocked, message = check_ssh_upload(tool_input)
        if blocked:
            if fallback_mode:
                consume_fallback_flag()
                print("WARNING: SSH FALLBACK - Deploy MCP timeout, using SSH upload", file=sys.stderr)
                sys.exit(0)
            else:
                print(message, file=sys.stderr)
                sys.exit(2)

    # Check 3: SCP uploads via Bash - BLOCKED unless fallback mode
    if tool_name == "Bash":
        blocked, message = check_scp_upload(tool_input)
        if blocked:
            if fallback_mode:
                consume_fallback_flag()
                print("WARNING: SCP FALLBACK - Deploy MCP timeout, using SCP upload", file=sys.stderr)
                sys.exit(0)
            else:
                print(message, file=sys.stderr)
                sys.exit(2)

    # All checks passed
    sys.exit(0)


if __name__ == "__main__":
    main()
