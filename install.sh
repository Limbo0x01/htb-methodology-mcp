#!/bin/sh
# One-line installer for Linux / macOS:
#   curl -LsSf https://raw.githubusercontent.com/Limbo0x01/htb-methodology-mcp/main/install.sh | sh
# Installs uv if missing, then registers htb-methodology in every MCP agent it finds.
set -e

if ! command -v uvx >/dev/null 2>&1; then
  echo "Installing uv (https://astral.sh/uv)..."
  curl -LsSf https://astral.sh/uv/install.sh | sh
  export PATH="$HOME/.local/bin:$HOME/.cargo/bin:$PATH"
fi

exec uvx --from git+https://github.com/Limbo0x01/htb-methodology-mcp htb-methodology-install "$@"
