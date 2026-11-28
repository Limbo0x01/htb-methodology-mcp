#!/usr/bin/env python3
"""Self-installer: register `htb-methodology` in every MCP agent found on this machine.

Run via the one-line bootstrap (see README) or directly once `uv` is installed:
    uvx --from git+https://github.com/Limbo0x01/htb-methodology-mcp htb-methodology-install

Detects Claude Desktop, Cursor, Windsurf (JSON config merge) and Claude Code, OpenCode
(their CLIs) on Linux / macOS / Windows, adds the server to each, then pre-downloads the
embedding model so the first query is fast. Safe to re-run; it never overwrites a config
file it cannot parse.
"""
import argparse
import json
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path

REPO = "git+https://github.com/Limbo0x01/htb-methodology-mcp"
NAME = "htb-methodology"
RUN = ["uvx", "--from", REPO, "htb-methodology-mcp"]  # how every agent launches the server
ENTRY = {"command": RUN[0], "args": RUN[1:]}


def _json_configs():
    """GUI agents configured by merging a JSON file. 'Installed' == its parent dir exists."""
    home = Path.home()
    system = platform.system()
    if system == "Darwin":
        claude = home / "Library/Application Support/Claude/claude_desktop_config.json"
    elif system == "Windows":
        claude = Path(os.environ.get("APPDATA", home / "AppData/Roaming")) / "Claude/claude_desktop_config.json"
    else:
        claude = home / ".config/Claude/claude_desktop_config.json"
    return {
        "Claude Desktop": claude,
        "Cursor": home / ".cursor/mcp.json",
        "Windsurf": home / ".codeium/windsurf/mcp_config.json",
    }


def _merge_json(path: Path) -> str:
    data = {}
    if path.exists():
        raw = path.read_text(encoding="utf-8").strip()
        if raw:
            try:
                data = json.loads(raw)
            except json.JSONDecodeError:
                return "skipped (existing config isn't valid JSON — add it by hand)"
    data.setdefault("mcpServers", {})[NAME] = ENTRY
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")
    return "added"


def _cli_add(exe: str, cmd: list):
    if not shutil.which(exe):
        return None  # agent not installed
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode == 0:
        return "added"
    msg = (r.stderr or r.stdout or "").lower()
    if "already" in msg or "exists" in msg:
        return "already configured"
    return f"error: {(r.stderr or r.stdout or '').strip()[:120]}"


def install_agents():
    results = {}
    for label, path in _json_configs().items():
        results[label] = _merge_json(path) if path.parent.exists() else None
    results["Claude Code"] = _cli_add("claude", ["claude", "mcp", "add", NAME, "-s", "user", "--", *RUN])
    results["OpenCode"] = _cli_add("opencode", ["opencode", "mcp", "add", "--global", NAME, "--", *RUN])
    return results


def prefetch_model():
    try:
        from fastembed import TextEmbedding
    except ImportError:
        print("  (fastembed not importable here — the model will download on first query instead)")
        return
    print("Downloading embedding model BAAI/bge-large-en-v1.5 (~1.3 GB, one time, cached)...")
    next(iter(TextEmbedding("BAAI/bge-large-en-v1.5").query_embed("warm up")))
    print("  model ready.")


def main():
    ap = argparse.ArgumentParser(description="Install htb-methodology into your MCP agents.")
    ap.add_argument("--skip-model", action="store_true", help="don't pre-download the embedding model")
    args = ap.parse_args()

    if not shutil.which("uvx"):
        print("WARNING: 'uvx' is not on PATH. Agents launch the server with 'uvx', so install uv first:\n"
              "  https://docs.astral.sh/uv/getting-started/installation/\n", file=sys.stderr)

    print(f"Installing '{NAME}' on {platform.system()}...\n")
    results = install_agents()
    any_added = False
    for label, status in results.items():
        if status is None:
            print(f"  -  {label:14} not found, skipped")
        else:
            print(f"  +  {label:14} {status}")
            any_added = any_added or status == "added"

    if not any_added:
        print("\nNo agents were newly configured. Paste this into any MCP client's config:")
        print(json.dumps({"mcpServers": {NAME: ENTRY}}, indent=2))

    print()
    if args.skip_model:
        print("Skipped model download (it will happen on the first query instead).")
    else:
        prefetch_model()
    print(f"\nDone. Restart your agent — the '{NAME}' tool (search_methodology) will appear.")


if __name__ == "__main__":
    main()
