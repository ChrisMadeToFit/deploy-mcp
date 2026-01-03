#!/usr/bin/env python3
"""
Hook: Clears deploy lock after operation is complete.
Can be used as a cleanup utility.
"""
import os

LOCK_FILE = os.path.expanduser("~/.claude/hooks/.deploy-hook-lock")

try:
    if os.path.exists(LOCK_FILE):
        os.remove(LOCK_FILE)
except:
    pass
