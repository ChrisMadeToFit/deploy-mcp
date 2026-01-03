# Deploy MCP Installer for Windows
# Run this script from the deploy-mcp directory

param(
    [switch]$IncludeOptionalHooks
)

$ErrorActionPreference = "Stop"

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  Deploy MCP Installer for Claude Code" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Paths
$ClaudeDir = "$env:USERPROFILE\.claude"
$McpDir = "$ClaudeDir\mcp-servers\deploy-mcp"
$HooksDir = "$ClaudeDir\hooks"
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path

Write-Host "Installation paths:" -ForegroundColor Yellow
Write-Host "  MCP Server: $McpDir"
Write-Host "  Hooks: $HooksDir"
Write-Host ""

# Create directories
Write-Host "Creating directories..." -ForegroundColor Green
New-Item -ItemType Directory -Force -Path $McpDir | Out-Null
New-Item -ItemType Directory -Force -Path $HooksDir | Out-Null

# Copy MCP server files
Write-Host "Copying MCP server files..." -ForegroundColor Green
Copy-Item "$ScriptDir\mcp-server\*" $McpDir -Force

# Copy hook scripts
Write-Host "Copying hook scripts..." -ForegroundColor Green
Copy-Item "$ScriptDir\hooks\*.py" $HooksDir -Force

# Copy optional hooks if requested
if ($IncludeOptionalHooks) {
    Write-Host "Copying optional hooks..." -ForegroundColor Green
    Copy-Item "$ScriptDir\hooks\optional\*.py" $HooksDir -Force
}

# Create config.json from example if it doesn't exist
$ConfigPath = "$McpDir\config.json"
if (-not (Test-Path $ConfigPath)) {
    Write-Host "Creating config.json from example..." -ForegroundColor Green
    Copy-Item "$ScriptDir\config.example.json" $ConfigPath

    Write-Host ""
    Write-Host "========================================" -ForegroundColor Yellow
    Write-Host "  IMPORTANT: Configure your server!" -ForegroundColor Yellow
    Write-Host "========================================" -ForegroundColor Yellow
    Write-Host ""
    Write-Host "Edit: $ConfigPath" -ForegroundColor White
    Write-Host ""
    Write-Host "Required settings:" -ForegroundColor White
    Write-Host "  ssh_key      - Path to your SSH private key"
    Write-Host "  ssh_host     - username@your-server.com"
    Write-Host "  server_base  - /var/www/html/your-site"
    Write-Host ""
} else {
    Write-Host "config.json already exists, skipping..." -ForegroundColor Yellow
}

# Install Python dependencies
Write-Host "Installing Python dependencies..." -ForegroundColor Green
try {
    pip install mcp --quiet
    Write-Host "  MCP package installed" -ForegroundColor Green
} catch {
    Write-Host "  WARNING: Could not install mcp package. Run 'pip install mcp' manually." -ForegroundColor Yellow
}

# Check for Python path
$PythonPath = (Get-Command python -ErrorAction SilentlyContinue).Source
if ($PythonPath) {
    Write-Host ""
    Write-Host "Python found at: $PythonPath" -ForegroundColor Green
} else {
    Write-Host ""
    Write-Host "WARNING: Python not found in PATH" -ForegroundColor Yellow
}

# Update settings.json
$SettingsPath = "$ClaudeDir\settings.json"
Write-Host ""
Write-Host "========================================" -ForegroundColor Yellow
Write-Host "  Configure Claude Code Hooks" -ForegroundColor Yellow
Write-Host "========================================" -ForegroundColor Yellow
Write-Host ""

if (Test-Path $SettingsPath) {
    Write-Host "Existing settings.json found at: $SettingsPath" -ForegroundColor White
    Write-Host ""
    Write-Host "You need to MERGE the hooks from:" -ForegroundColor White
    Write-Host "  $ScriptDir\templates\settings.json" -ForegroundColor Cyan
    Write-Host ""
    Write-Host "Into your existing settings.json" -ForegroundColor White
    Write-Host ""
    Write-Host "Replace `$HOME` with your actual home path:" -ForegroundColor Yellow
    Write-Host "  $env:USERPROFILE" -ForegroundColor Cyan
} else {
    Write-Host "No settings.json found. Creating from template..." -ForegroundColor Green

    # Read template and replace $HOME with actual path
    $SettingsContent = Get-Content "$ScriptDir\templates\settings.json" -Raw
    $SettingsContent = $SettingsContent -replace '\$HOME', $env:USERPROFILE.Replace('\', '/')

    # Write settings.json
    $SettingsContent | Set-Content $SettingsPath -Encoding UTF8
    Write-Host "Created: $SettingsPath" -ForegroundColor Green
}

# Final instructions
Write-Host ""
Write-Host "========================================" -ForegroundColor Green
Write-Host "  Installation Complete!" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Green
Write-Host ""
Write-Host "Next steps:" -ForegroundColor Yellow
Write-Host "  1. Edit config.json with your server details"
Write-Host "  2. Verify hooks are in settings.json"
Write-Host "  3. Add CLAUDE.md instructions (see templates/CLAUDE.md)"
Write-Host "  4. Restart Claude Code: claude --resume"
Write-Host ""
Write-Host "Test SSH connection:" -ForegroundColor Yellow
Write-Host "  ssh -i ~/.ssh/id_ed25519 user@your-server.com echo OK"
Write-Host ""

# Optional: Open config for editing
$OpenConfig = Read-Host "Open config.json in notepad? (y/n)"
if ($OpenConfig -eq 'y') {
    notepad $ConfigPath
}
