# Troubleshooting Guide

Common issues and solutions for Deploy MCP.

---

## SSH Connection Issues

### "Permission denied (publickey)"

**Cause:** SSH key not found or not authorized on server.

**Solutions:**
1. Verify SSH key path in config.json:
   ```json
   "ssh_key": "C:/Users/YOU/.ssh/id_ed25519"
   ```

2. Test SSH connection manually:
   ```powershell
   ssh -i ~/.ssh/id_ed25519 user@server.com echo OK
   ```

3. Ensure key is added to server's `~/.ssh/authorized_keys`

4. Check key permissions (Windows):
   ```powershell
   icacls ~/.ssh/id_ed25519
   # Should only be readable by your user
   ```

---

### "Connection timed out"

**Cause:** Server unreachable or firewall blocking.

**Solutions:**
1. Check server is online
2. Verify hostname/IP in config.json
3. Check if port 22 is open:
   ```powershell
   Test-NetConnection -ComputerName your-server.com -Port 22
   ```

---

### "Host key verification failed"

**Cause:** Server's SSH key changed or not in known_hosts.

**Solution:**
```powershell
# Connect once manually to accept the key
ssh user@server.com
# Type 'yes' when prompted
```

---

## Timeout Errors

### "TIMEOUT! Operation took over 30 seconds"

**Cause:** Slow network, large file, or server lag.

**Solutions:**

1. **Retry the operation** - often works on second attempt

2. **Increase timeout** in config.json:
   ```json
   "max_timeout": 60
   ```

3. **Use SSH fallback** (temporary):
   ```powershell
   echo. > ~/.claude/.deploy_fallback
   # Valid for 5 minutes
   ```

4. **Check server load** - high CPU/disk usage can slow SCP

---

## Lock File Issues

### "BLOCKED: Another deploy operation is running"

**Cause:** Previous operation didn't release lock, or parallel call attempted.

**Solutions:**

1. **Wait** - locks auto-expire after 30 seconds

2. **Clear lock manually:**
   ```powershell
   python ~/.claude/hooks/deploy-clear-lock.py
   ```

3. **Or delete directly:**
   ```powershell
   del ~/.claude/hooks/.deploy-hook-lock
   ```

---

### Lock file keeps appearing

**Cause:** Hook not clearing lock after operation.

**Solution:** Ensure deploy-timeout-check.py is configured in PostToolUse:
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

## Configuration Issues

### "ERROR: ssh_host not configured in config.json"

**Solution:** Edit `~/.claude/mcp-servers/deploy-mcp/config.json`:
```json
{
  "ssh_host": "username@your-server.com",
  "server_base": "/var/www/html/your-site"
}
```

---

### "ERROR: File does not exist"

**Cause:** Local file path incorrect or file deleted.

**Solutions:**
1. Check file path is absolute (starts with C:/)
2. Verify file exists before deploy_sync
3. Use correct path separators (/ or \\)

---

## Hook Issues

### Hook not running

**Symptoms:** FTP/SCP uploads not being blocked

**Solutions:**

1. **Check settings.json syntax:**
   ```powershell
   # Validate JSON
   python -c "import json; json.load(open('~/.claude/settings.json'))"
   ```

2. **Verify Python path:**
   ```powershell
   where python
   # Should return path like C:\Python312\python.exe
   ```

3. **Test hook manually:**
   ```powershell
   echo '{"tool_name": "Bash"}' | python ~/.claude/hooks/file-upload-validator.py
   echo $LASTEXITCODE
   # Should return 0
   ```

4. **Check hook file exists:**
   ```powershell
   ls ~/.claude/hooks/
   ```

---

### "python" not recognized

**Cause:** Python not in PATH.

**Solutions:**

1. **Use full path in settings.json:**
   ```json
   "command": "C:/Users/YOU/AppData/Local/Programs/Python/Python312/python.exe ~/.claude/hooks/deploy-single-call.py"
   ```

2. **Or add Python to PATH:**
   - Settings > System > Environment Variables
   - Add Python directory to PATH

---

## MCP Server Issues

### Server not appearing in Claude Code

**Solutions:**

1. **Check MCP server is running:**
   ```powershell
   # Test server startup
   cd ~/.claude/mcp-servers/deploy-mcp
   python server.py
   ```

2. **Check pyproject.toml exists:**
   ```powershell
   cat ~/.claude/mcp-servers/deploy-mcp/pyproject.toml
   ```

3. **Restart Claude Code:**
   ```powershell
   claude --resume
   ```

---

### "ModuleNotFoundError: No module named 'mcp'"

**Solution:**
```powershell
pip install mcp
```

---

## WordPress Cache Issues

### Cache not flushing

**Cause:** WP-CLI not installed or wrong path.

**Solutions:**

1. **Verify WP-CLI on server:**
   ```bash
   ssh user@server.com "wp --info"
   ```

2. **Check WordPress path** - default is `/var/www/html`, adjust in server.py if different

3. **Test manually:**
   ```bash
   ssh user@server.com "wp cache flush --path=/var/www/html"
   ```

---

## Getting Help

If you're still stuck:

1. **Check logs:**
   ```powershell
   cat ~/.claude/mcp-servers/deploy-mcp/.deploy.log
   ```

2. **Enable verbose output** by adding print statements to hooks

3. **Open an issue** on GitHub with:
   - Error message
   - Contents of config.json (remove sensitive data)
   - Relevant log entries
