#!/usr/bin/env python3
"""
Deploy MCP Server - Secure file deployment for Claude Code

Features:
- MAX 30 seconds per operation (configurable)
- Atomic file locking (no parallel operations)
- Mandatory file comparison before upload
- Detailed logging for diagnostics

Configuration: config.json in same directory
"""

import subprocess
import os
import json
import time
import sys
import msvcrt  # Windows atomic file locking
from pathlib import Path
from datetime import datetime
from mcp.server.fastmcp import FastMCP

# Paths
CONFIG_FILE = Path(__file__).parent / "config.json"
LOCK_FILE = Path(__file__).parent / ".deploy.lock"
COMPARED_FILES_PATH = Path(__file__).parent / ".compared-files.json"
LOG_FILE = Path(__file__).parent / ".deploy.log"

# Default configuration
DEFAULT_CONFIG = {
    "ssh_key": "~/.ssh/id_ed25519",
    "ssh_host": "",
    "server_base": "",
    "local_backup_dir": "",
    "max_timeout": 30,
    "compare_expiry_seconds": 1800
}


def load_config() -> dict:
    """Load configuration from config.json or use defaults."""
    config = DEFAULT_CONFIG.copy()

    if CONFIG_FILE.exists():
        try:
            user_config = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
            config.update(user_config)
        except Exception as e:
            log(f"CONFIG ERROR: {e}")

    # Expand ~ in paths
    config["ssh_key"] = os.path.expanduser(config["ssh_key"])
    if config["local_backup_dir"]:
        config["local_backup_dir"] = os.path.expanduser(config["local_backup_dir"])
    else:
        config["local_backup_dir"] = os.path.expanduser("~/Desktop")

    return config


# Load configuration
CONFIG = load_config()
SSH_KEY = CONFIG["ssh_key"]
SSH_HOST = CONFIG["ssh_host"]
SERVER_BASE = CONFIG["server_base"]
LOCAL_BACKUP_DIR = CONFIG["local_backup_dir"]
MAX_TIMEOUT = CONFIG["max_timeout"]
COMPARE_EXPIRY_SECONDS = CONFIG["compare_expiry_seconds"]


def log(msg: str):
    """Log with timestamp to file."""
    try:
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(f"{datetime.now().strftime('%H:%M:%S.%f')[:-3]} {msg}\n")
    except:
        pass


# Log startup
log("=" * 50)
log("MCP SERVER STARTED")
log(f"SSH_HOST: {SSH_HOST}")
log(f"SERVER_BASE: {SERVER_BASE}")

# Validate configuration
if not SSH_HOST:
    log("WARNING: ssh_host not configured in config.json")
if not SERVER_BASE:
    log("WARNING: server_base not configured in config.json")

mcp = FastMCP("Deploy MCP", json_response=True)


# Global lock state - holds file handle while locked
_lock_fd = None


def acquire_lock() -> tuple[bool, str]:
    """
    Acquire exclusive lock using Windows msvcrt atomic file locking.
    Returns (success, message).
    """
    global _lock_fd
    log("LOCK: Attempting to acquire...")

    # If we already hold the lock, allow re-entry
    if _lock_fd is not None:
        log("LOCK: Already held by this process")
        return True, "OK (re-entrant)"

    try:
        # Open/create lock file
        _lock_fd = open(LOCK_FILE, 'w')

        # Try to acquire exclusive lock (non-blocking)
        msvcrt.locking(_lock_fd.fileno(), msvcrt.LK_NBLCK, 1)

        # Write our PID for debugging
        _lock_fd.write(str(os.getpid()))
        _lock_fd.flush()

        log(f"LOCK: Acquired by PID {os.getpid()}")
        return True, "OK"

    except IOError as e:
        # Lock is held by another process
        log(f"LOCK: BLOCKED - {e}")
        if _lock_fd:
            try:
                _lock_fd.close()
            except:
                pass
            _lock_fd = None
        return False, "BLOCKED: Another deploy operation is running. Wait for it to finish!"

    except Exception as e:
        log(f"LOCK: ERROR - {e}")
        if _lock_fd:
            try:
                _lock_fd.close()
            except:
                pass
            _lock_fd = None
        return False, f"Lock error: {e}"


def release_lock():
    """Release the exclusive lock."""
    global _lock_fd

    if _lock_fd is None:
        log("LOCK: Nothing to release")
        return

    try:
        msvcrt.locking(_lock_fd.fileno(), msvcrt.LK_UNLCK, 1)
        log("LOCK: Released")
    except Exception as e:
        log(f"LOCK: Release error - {e}")
    finally:
        try:
            _lock_fd.close()
        except:
            pass
        _lock_fd = None


def clear_active():
    """Alias for release_lock for backwards compatibility."""
    release_lock()


def run_cmd(args: list, timeout: int = None) -> tuple[bool, str]:
    """Run command with strict timeout - kills process on Windows."""
    if timeout is None:
        timeout = MAX_TIMEOUT

    cmd_name = args[0] if args else "unknown"
    log(f"CMD START: {cmd_name} (timeout={timeout}s)")
    start = time.time()

    try:
        proc = subprocess.Popen(
            args,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            stdin=subprocess.DEVNULL,
            text=True
        )
        try:
            stdout, stderr = proc.communicate(timeout=timeout)
            elapsed = time.time() - start
            log(f"CMD DONE: {cmd_name} ({elapsed:.1f}s, rc={proc.returncode})")
            if proc.returncode == 0:
                return True, stdout
            return False, stderr or "Command failed"
        except subprocess.TimeoutExpired:
            log(f"CMD TIMEOUT: {cmd_name} - killing process")
            proc.kill()
            proc.wait(timeout=5)
            log(f"CMD KILLED: {cmd_name}")
            return False, f"TIMEOUT! Operation took over {timeout} seconds."
    except Exception as e:
        log(f"CMD ERROR: {cmd_name} - {e}")
        return False, str(e)


def scp_download(remote: str, local: str) -> tuple[bool, str]:
    """Download via SCP."""
    ok, out = run_cmd([
        "scp", "-i", SSH_KEY,
        "-o", "BatchMode=yes",
        "-o", "ConnectTimeout=5",
        f"{SSH_HOST}:{remote}", local
    ])
    return ok, f"Downloaded: {remote}" if ok else out


def scp_upload(local: str, remote: str) -> tuple[bool, str]:
    """Upload via SCP."""
    ok, out = run_cmd([
        "scp", "-i", SSH_KEY,
        "-o", "BatchMode=yes",
        "-o", "ConnectTimeout=5",
        local, f"{SSH_HOST}:{remote}"
    ])
    return ok, f"Uploaded: {local} -> {remote}" if ok else out


def ssh_check(remote: str) -> tuple[bool, str]:
    """Check if file exists on server."""
    ok, out = run_cmd([
        "ssh", "-i", SSH_KEY,
        "-o", "BatchMode=yes",
        "-o", "ConnectTimeout=5",
        SSH_HOST, f"test -f '{remote}' && echo OK"
    ], timeout=10)
    return "OK" in out, "File exists" if "OK" in out else "File does NOT exist"


def diff_files(f1: str, f2: str) -> tuple[bool, str]:
    """Compare files with fc.exe (Windows)."""
    ok, out = run_cmd(["fc.exe", f1, f2], timeout=10)
    if "no differences" in out.lower() or (ok and not out.strip()):
        return True, "IDENTICAL - no changes"
    return True, out[:1500] if out else "Files are different"


# Compared files management
def load_compared() -> dict:
    if COMPARED_FILES_PATH.exists():
        try:
            data = json.loads(COMPARED_FILES_PATH.read_text())
            now = time.time()
            return {k: v for k, v in data.items() if now - v["time"] < COMPARE_EXPIRY_SECONDS}
        except:
            pass
    return {}


def save_compared(data: dict):
    COMPARED_FILES_PATH.write_text(json.dumps(data, indent=2))


def mark_compared(local: str, remote: str, diff: str):
    data = load_compared()
    data[local.lower()] = {"time": time.time(), "remote": remote, "diff": diff[:300]}
    save_compared(data)


def is_compared(local: str) -> dict | None:
    return load_compared().get(local.lower())


def clear_compared(local: str):
    data = load_compared()
    if local.lower() in data:
        del data[local.lower()]
        save_compared(data)


def get_remote_path(local_file: str, remote_path: str = "") -> str:
    """Get full remote path."""
    if remote_path and remote_path.startswith("/"):
        return remote_path
    filename = os.path.basename(local_file)
    if remote_path:
        return f"{SERVER_BASE}/{remote_path}"
    return f"{SERVER_BASE}/{filename}"


@mcp.tool()
def deploy_sync(local_file: str, remote_path: str = "") -> str:
    """
    Sync a file to server (download -> compare -> ready for upload).
    MAX 30 seconds. NO parallel calls.
    """
    if not SSH_HOST:
        return "ERROR: ssh_host not configured in config.json"
    if not SERVER_BASE and not remote_path:
        return "ERROR: server_base not configured in config.json"

    can_run, msg = acquire_lock()
    if not can_run:
        return f"ERROR: {msg}"

    try:
        if not os.path.exists(local_file):
            return f"ERROR: File does not exist: {local_file}"

        remote = get_remote_path(local_file, remote_path)
        filename = os.path.basename(local_file)
        name, ext = os.path.splitext(filename)
        backup = os.path.join(LOCAL_BACKUP_DIR, f"{name}.server{ext}")

        result = [f"SYNC: {filename}"]

        # Step 1: Check remote exists
        ok, msg = ssh_check(remote)
        if not ok:
            return f"ERROR: {msg}\nPath: {remote}"
        result.append(f"OK: {msg}")

        # Step 2: Download
        ok, msg = scp_download(remote, backup)
        if not ok:
            return f"ERROR: Download failed: {msg}"
        result.append(f"OK: {msg}")

        # Step 3: Diff
        ok, diff = diff_files(backup, local_file)
        result.append(f"\n{diff}")

        # Mark ready for upload
        mark_compared(local_file, remote, diff)
        result.append(f"\nREADY FOR UPLOAD - run deploy_upload")

        return "\n".join(result)
    finally:
        clear_active()


@mcp.tool()
def deploy_upload(local_file: str, remote_path: str = "") -> str:
    """
    Upload file to server (only after sync/compare).
    MAX 30 seconds.
    """
    if not SSH_HOST:
        return "ERROR: ssh_host not configured in config.json"

    log(f"UPLOAD START: {os.path.basename(local_file)}")
    start = time.time()

    can_run, msg = acquire_lock()
    if not can_run:
        log(f"UPLOAD BLOCKED: {msg}")
        return f"ERROR: {msg}"

    log("UPLOAD: Lock acquired")
    try:
        info = is_compared(local_file)
        if not info:
            log("UPLOAD ERROR: No compare flag")
            return "ERROR: Run deploy_sync first!"

        if not os.path.exists(local_file):
            log(f"UPLOAD ERROR: File not found")
            return f"ERROR: File does not exist: {local_file}"

        remote = info.get("remote") or get_remote_path(local_file, remote_path)
        log(f"UPLOAD: Starting SCP to {remote}")

        ok, msg = scp_upload(local_file, remote)
        elapsed = time.time() - start

        if ok:
            clear_compared(local_file)
            log(f"UPLOAD DONE: {elapsed:.1f}s")
            return f"SUCCESS: {msg}\nUpload flag closed"

        log(f"UPLOAD FAILED: {msg}")
        return f"ERROR: {msg}"
    finally:
        clear_active()
        log(f"UPLOAD: Lock released")


@mcp.tool()
def deploy_download(remote_path: str, local_path: str = "") -> str:
    """Download file from server."""
    if not SSH_HOST:
        return "ERROR: ssh_host not configured in config.json"

    can_run, msg = acquire_lock()
    if not can_run:
        return f"ERROR: {msg}"

    try:
        if not remote_path.startswith("/"):
            if not SERVER_BASE:
                return "ERROR: server_base not configured and remote_path is not absolute"
            remote_path = f"{SERVER_BASE}/{remote_path}"

        if not local_path:
            fn = os.path.basename(remote_path)
            name, ext = os.path.splitext(fn)
            local_path = os.path.join(LOCAL_BACKUP_DIR, f"{name}.server{ext}")

        ok, msg = scp_download(remote_path, local_path)
        return f"SUCCESS: {msg}" if ok else f"ERROR: {msg}"
    finally:
        clear_active()


@mcp.tool()
def deploy_compare(server_file: str, local_file: str) -> str:
    """Compare server and local file."""
    if not os.path.exists(server_file):
        return f"ERROR: Server file does not exist: {server_file}"
    if not os.path.exists(local_file):
        return f"ERROR: Local file does not exist: {local_file}"

    ok, diff = diff_files(server_file, local_file)
    if ok:
        mark_compared(local_file, os.path.basename(local_file), diff)
        return f"SUCCESS: Comparison OK\n\n{diff}\n\nRun deploy_upload to upload"
    return f"ERROR: {diff}"


@mcp.tool()
def deploy_status() -> str:
    """Show open upload flags."""
    data = load_compared()
    if not data:
        return "No open flags"

    result = ["OPEN FLAGS:"]
    for path, info in data.items():
        age = int((time.time() - info["time"]) / 60)
        remaining = int(COMPARE_EXPIRY_SECONDS / 60) - age
        result.append(f"  - {os.path.basename(path)} ({remaining}min remaining)")
    return "\n".join(result)


@mcp.tool()
def deploy_flush_cache() -> str:
    """Flush WordPress cache (runs in background)."""
    if not SSH_HOST:
        return "ERROR: ssh_host not configured in config.json"

    try:
        subprocess.Popen(
            ["ssh", "-i", SSH_KEY, "-o", "ConnectTimeout=5", SSH_HOST,
             "nohup wp cache flush --path=/var/www/html > /dev/null 2>&1 &"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )
        return "SUCCESS: Cache flush started"
    except Exception as e:
        return f"ERROR: {e}"


if __name__ == "__main__":
    # Warmup SSH connection on startup
    if SSH_HOST:
        log("WARMUP: Testing SSH connection...")
        try:
            result = subprocess.run(
                ["ssh", "-i", SSH_KEY, "-o", "BatchMode=yes", "-o", "ConnectTimeout=3",
                 SSH_HOST, "echo OK"],
                capture_output=True, text=True, timeout=5
            )
            if "OK" in result.stdout:
                log("WARMUP: SSH OK")
            else:
                log(f"WARMUP: SSH failed - {result.stderr}")
        except Exception as e:
            log(f"WARMUP: SSH error - {e}")
    else:
        log("WARMUP: Skipped - ssh_host not configured")

    log("MCP SERVER READY")
    mcp.run()
