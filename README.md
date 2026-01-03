# Deploy MCP

**Sikker fil-deployment for Claude Code (Windows)**

En MCP server der giver Claude Code sikker adgang til at uploade filer til din server via SCP - med obligatorisk sammenligning før upload, atomisk fil-locking og timeout-beskyttelse.

---

## Features

- **Sikker SCP-baseret upload** - Ingen direkte FTP/SSH uploads tilladt
- **Obligatorisk sammenligning** - Server-version downloades og sammenlignes før upload
- **Atomisk fil-locking** - Kun en deploy-operation ad gangen (Windows msvcrt)
- **30-sekunders timeout** - Automatisk process kill ved hængende forbindelser
- **Hook-baseret sikkerhed** - Blokerer usikre upload-metoder automatisk
- **WordPress integration** - Cache flush kommando inkluderet

---

## Quick Start

### 1. Download og installer

```powershell
# Klon repository
git clone https://github.com/YOUR-USERNAME/deploy-mcp.git
cd deploy-mcp

# Kør installer
.\install.ps1
```

### 2. Konfigurer din server

Rediger `~/.claude/mcp-servers/deploy-mcp/config.json`:

```json
{
  "ssh_key": "C:/Users/DIT-BRUGERNAVN/.ssh/id_ed25519",
  "ssh_host": "bruger@din-server.com",
  "server_base": "/var/www/html/din-side",
  "local_backup_dir": "C:/Users/DIT-BRUGERNAVN/Desktop",
  "max_timeout": 30,
  "compare_expiry_seconds": 1800
}
```

### 3. Tilf?j til Claude Code settings

Merge `templates/settings.json` ind i din `~/.claude/settings.json` (eller brug installeren).

### 4. Tilf?j CLAUDE.md instruktioner

Kopier indholdet fra `templates/CLAUDE.md` til din projekt- eller globale CLAUDE.md fil.

### 5. Genstart Claude Code

```powershell
claude --resume
```

---

## Tools

| Tool | Beskrivelse |
|------|-------------|
| `deploy_sync` | Download server-version, sammenlign med lokal, marker klar til upload |
| `deploy_upload` | Upload fil til server (kun efter sync/compare) |
| `deploy_download` | Download fil fra server |
| `deploy_compare` | Sammenlign to lokale filer |
| `deploy_status` | Vis abne upload-flags |
| `deploy_flush_cache` | Flush WordPress cache (asynkron) |

---

## Workflow

### For EKSISTERENDE filer pa serveren

```
1. deploy_sync("C:/Users/dig/projekt/fil.php")
   -> Downloader server-version til Desktop
   -> Sammenligner med din lokale fil
   -> Marker filen som "klar til upload"

2. [Rediger filen lokalt efter behov]

3. deploy_upload("C:/Users/dig/projekt/fil.php")
   -> Uploader til serveren
   -> Lukker upload-flaget automatisk

4. deploy_flush_cache()  (valgfrit for WordPress)
```

### For NYE filer

```
1. [Opret filen lokalt]

2. deploy_upload("C:/Users/dig/projekt/ny-fil.php", "/var/www/html/sti/ny-fil.php")
   -> Specificer fuld remote path for nye filer
```

---

## Hooks

Hooks sikrer at Claude Code ALTID bruger Deploy MCP i stedet for usikre alternativer.

### Obligatoriske hooks

| Hook | Type | Formal |
|------|------|--------|
| `deploy-single-call.py` | PreToolUse | Blokerer parallelle deploy-operationer |
| `deploy-timeout-check.py` | PostToolUse | Advarer ved timeout (>30 sek) |
| `file-upload-validator.py` | PreToolUse | Blokerer FTP/SSH/SCP uploads |
| `deploy-clear-lock.py` | - | Rydder lock-fil |

### Valgfrie hooks (i `hooks/optional/`)

| Hook | Type | Formal |
|------|------|--------|
| `auto-commit.py` | Stop | Auto-commit ved session slut (2+ filer) |
| `mark-scp-verified.py` | PostToolUse | SCP verifikation via rsync --dry-run |

---

## Krav

- **Windows 10/11**
- **Python 3.10+**
- **Claude Code CLI**
- **SSH key-based authentication** til din server
- **SCP** (inkluderet med Git for Windows eller OpenSSH)

---

## Installation (manuel)

Hvis du ikke vil bruge `install.ps1`:

1. Kopier `mcp-server/` til `~/.claude/mcp-servers/deploy-mcp/`
2. Kopier `hooks/*.py` til `~/.claude/hooks/`
3. Opret `config.json` fra `config.example.json`
4. Tilf?j hooks til `~/.claude/settings.json`
5. Installer MCP dependency: `pip install mcp`

---

## Troubleshooting

Se [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md) for losninger til:

- SSH forbindelsesproblemer
- Timeout errors
- "Lock file stuck" fejl
- Permission denied

---

## Sikkerhed

Deploy MCP er designet til at forhindre utilsigtede overskrivninger:

1. **Ingen direkte uploads** - FTP, SSH `cat >`, SCP kommandoer blokeres
2. **Obligatorisk sammenligning** - Du ser altid hvad der er pa serveren for du overskriver
3. **Enkel operation** - Kun en upload ad gangen via atomisk locking
4. **Timeout beskyttelse** - Hangende forbindelser drabas efter 30 sekunder
5. **Flag-baseret workflow** - Upload-flag udlober efter 30 minutter

---

## Licens

MIT License - se [LICENSE](LICENSE)

---

## Bidrag

Pull requests er velkomne! For storre andringer, opret venligst en issue forst.
