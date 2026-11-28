# htb-methodology-mcp

An MCP server that gives any AI agent one tool — **`search_methodology`** — over **2,179
generalized Hack The Box technique cards** distilled from 543 writeups.

Each card is `signal → vuln_class → how_to_test → exploit → payoff → tools`. The point is to
recognize and exploit a vulnerability **class** on a *new* target from what you observe during
recon — not to look up a specific box's answer.

Self-contained: no database, no server to run, no network at search time. The cards and their
embeddings ship inside the package; brute-force cosine over 2,179 rows is instant. On the first
query it downloads the `bge-large-en-v1.5` embedding model (~1.3 GB, cached once).

## Install (one line, in your agent)

You need [`uv`](https://docs.astral.sh/uv/) (`curl -LsSf https://astral.sh/uv/install.sh | sh`).
Then point your agent's MCP config at it — `uvx` downloads, caches and runs it on first launch:

```jsonc
{
  "mcpServers": {
    "htb-methodology": {
      "command": "uvx",
      "args": ["--from", "git+https://github.com/<you>/htb-methodology-mcp", "htb-methodology-mcp"]
    }
  }
}
```

Replace the `--from` target with wherever you host it (see below). Config file locations:

| Agent | File | Key |
|-------|------|-----|
| Claude Desktop | `~/.config/Claude/claude_desktop_config.json` (macOS: `~/Library/Application Support/Claude/`) | `mcpServers` |
| Claude Code | `claude mcp add htb-methodology -- uvx --from <target> htb-methodology-mcp` | — |
| Cursor | `~/.cursor/mcp.json` | `mcpServers` |
| OpenCode | `opencode mcp add --global htb-methodology -- uvx --from <target> htb-methodology-mcp` | `mcp.servers` |

Restart the agent; `search_methodology` appears in its tool list.

### `--from` targets (pick how you share it)
- **Git repo:** `git+https://github.com/<you>/htb-methodology-mcp` (public, or private with a token).
- **Local folder / zip:** `/path/to/htb-methodology-mcp` — hand friends the folder, no hosting.
- **PyPI:** publish it, then drop `--from ...` entirely: `"args": ["htb-methodology-mcp"]`.

## Options
- `HTB_METHKB_EXCLUDE="cap,active"` — hide those source machines' own cards, so the tool can't
  leak the writeup of the box you're currently solving. Optional; default shows everything.

## Verify it works
```bash
printf '%s\n' \
  '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{}}' \
  '{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"search_methodology","arguments":{"query":"numeric id in URL returns other users data","limit":3}}}' \
  | uvx --from . htb-methodology-mcp
```

## Note on content
The cards are generalized methodology derived from 0xdf's public HTB writeups. Share within
whatever that content's terms allow — prefer a private repo or a direct hand-off to friends
over a public PyPI listing.
