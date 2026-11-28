# One-line installer for Windows (PowerShell):
#   irm https://raw.githubusercontent.com/Limbo0x01/htb-methodology-mcp/main/install.ps1 | iex
# Installs uv if missing, then registers htb-methodology in every MCP agent it finds.
$ErrorActionPreference = "Stop"

if (-not (Get-Command uvx -ErrorAction SilentlyContinue)) {
  Write-Host "Installing uv (https://astral.sh/uv)..."
  powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
  $env:Path = "$env:USERPROFILE\.local\bin;$env:Path"
}

uvx --from git+https://github.com/Limbo0x01/htb-methodology-mcp htb-methodology-install @args
