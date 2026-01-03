# Hook Documentation

This document explains each hook script and how to configure them.

---

## Overview

Hooks are Python scripts that run before or after Claude Code executes certain tools. Deploy MCP uses hooks to:

1. **Enforce secure uploads** - Block direct FTP/SSH/SCP uploads
2. **Prevent parallel operations** - Only one deploy at a time
3. **Detect timeouts** - Warn when operations take too long

---

## Required Hooks

### deploy-single-call.py

**Type:** PreToolUse
**Matcher:** `mcp__deploy-mcp__`

Blocks parallel deploy-mcp calls. Creates a lock file that expires after 30 seconds.

**How it works:**
1. Checks if `.deploy-hook-lock` exists and is less than 30 seconds old
2. If lock exists, blocks the operation
3. If no lock, creates one and allows operation

**Configuration in settings.json:**
```json
{
  "matcher": "mcp__deploy-mcp__",
  "hooks": [{
    "type": "command",
    "command": "python ~/.claude/hooks/deploy-single-call.py",
    "timeout": 5
  }]
}
```

---

### deploy-timeout-check.py

**Type:** PostToolUse
**Matcher:** `mcp__deploy-mcp__`

Checks if the deploy operation took longer than 30 seconds and warns the user.

**How it works:**
1. Reads lock file timestamp
2. If operation took > 30 seconds, prints warning
3. Clears the lock file

**Configuration in settings.json:**
```json
{
  "matcher": "mcp__deploy-mcp__",
  "hooks": [{
    "type": "command",
    "command": "python ~/.claude/hooks/deploy-timeout-check.py",
    "timeout": 5
  }]
}
```

---

### file-upload-validator.py

**Type:** PreToolUse
**Matcher:** `Bash`, `mcp__ftp-server__upload-file`, `mcp__ssh-mcp__exec`

The main security hook. Blocks all direct file uploads and forces use of Deploy MCP.

**What it blocks:**
- FTP uploads (always blocked)
- SSH upload commands (`cat >`, `tee /`, `echo >`)
- SCP uploads via Bash

**Fallback mode:**
If Deploy MCP times out, you can enable SSH fallback:
```powershell
# Create fallback flag (valid for 5 minutes)
echo. > ~/.claude/.deploy_fallback
```

**Configuration in settings.json:**
```json
{
  "matcher": "Bash",
  "hooks": [{
    "type": "command",
    "command": "python ~/.claude/hooks/file-upload-validator.py",
    "timeout": 5
  }]
}
```

---

### deploy-clear-lock.py

Utility script to manually clear the lock file if it gets stuck.

**Usage:**
```powershell
python ~/.claude/hooks/deploy-clear-lock.py
```

---

## Optional Hooks

These hooks are in the `hooks/optional/` folder and need to be copied manually if desired.

### auto-commit.py

**Type:** Stop
**Matcher:** (none - runs on all stops)

Automatically commits changes when Claude Code session ends, if 2+ files were modified.

**How it works:**
1. Runs on every Stop event
2. Checks if in a git repository
3. If 2+ files changed, creates an auto-commit

**Configuration in settings.json:**
```json
{
  "hooks": [{
    "type": "command",
    "command": "python ~/.claude/hooks/auto-commit.py",
    "timeout": 15
  }]
}
```

---

### mark-scp-verified.py

**Type:** PostToolUse
**Matcher:** `Bash`

Allows SCP uploads after running `rsync --dry-run` for verification.

**How it works:**
1. When you run `rsync --dry-run`, it marks SCP as verified
2. The next SCP upload is allowed
3. Verification is reset after the upload

**Use case:** For workflows where you want to verify changes before uploading.

---

## Hook Exit Codes

| Exit Code | Meaning |
|-----------|---------|
| 0 | Allow - operation continues |
| 1 | Block - operation is blocked, message shown |
| 2 | Block - operation is blocked (hard block) |

---

## Troubleshooting Hooks

### Hook not running?

1. Check the matcher in settings.json matches the tool name
2. Verify Python path is correct
3. Check hook file has correct permissions

### Hook blocking incorrectly?

1. Check the hook's stderr output for messages
2. Manually run the hook to test:
   ```powershell
   echo '{"tool_name": "Bash", "tool_input": {"command": "scp file.txt user@host:/path"}}' | python ~/.claude/hooks/file-upload-validator.py
   ```

### Lock file stuck?

Run the clear script:
```powershell
python ~/.claude/hooks/deploy-clear-lock.py
```

Or manually delete:
```powershell
del ~/.claude/hooks/.deploy-hook-lock
```
