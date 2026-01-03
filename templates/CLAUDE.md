# Deploy MCP Instructions

Add this section to your global or project CLAUDE.md file.

---

## Server & Deployment

### CRITICAL: ONLY use Deploy MCP for file transfers!

**NEVER USE:**
- SCP commands directly
- FTP MCP tools
- rsync commands
- SSH for file upload (cat >, echo >, tee)

**ALWAYS USE:**
- `deploy_sync` - Sync existing file (download -> compare -> ready for upload)
- `deploy_upload` - Upload file to server
- `deploy_download` - Download file from server
- `deploy_compare` - Compare two local files
- `deploy_status` - Show open upload flags
- `deploy_flush_cache` - Flush WordPress cache

### Deploy MCP Workflow

**For EXISTING files on server:**
1. `deploy_sync(local_file)` - Downloads server version and compares
2. Edit file locally as needed
3. `deploy_upload(local_file)` - Uploads to server
4. `deploy_flush_cache()` - Flush cache (optional, for WordPress)

**For NEW files:**
1. Create file locally
2. `deploy_upload(local_file, remote_path)` - Upload with full remote path
3. `deploy_flush_cache()` - Flush cache (optional)

### Server Paths

Configure these in your config.json:

| Setting | Your Value |
|---------|------------|
| `ssh_host` | username@your-server.com |
| `server_base` | /var/www/html/your-site |

### Important Rules

- **ALWAYS** download before editing - verify local changes don't overwrite newer server versions
- **ALWAYS** test on staging before live deployment
- **NEVER** modify production files without sync first

---

## Example Usage

```
# Sync an existing file
deploy_sync("C:/Users/me/project/header.php")

# After editing, upload it
deploy_upload("C:/Users/me/project/header.php")

# Flush cache
deploy_flush_cache()
```
