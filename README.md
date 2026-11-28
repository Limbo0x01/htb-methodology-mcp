# htb-methodology-mcp

An MCP server that gives any AI agent one tool — **`search_methodology`** — over **2,179
generalized Hack The Box technique cards** distilled from 543 writeups.

Each card is `signal → vuln_class → how_to_test → exploit → payoff → tools`. The point is to
recognize and exploit a vulnerability **class** on a *new* target from what you observe during
recon — not to look up a specific box's answer.

Self-contained: no database, no server to run, no network at search time. The cards and their
embeddings ship inside the package; a query is matched by brute-force cosine over 2,179 rows
(instant).

## Install — one line

The installer installs `uv` if needed, then **finds every MCP agent on your machine**
(Claude Desktop, Claude Code, Cursor, Windsurf, OpenCode) and registers the server in each —
Linux, macOS, and Windows.

**Linux / macOS:**
```sh
curl -LsSf https://raw.githubusercontent.com/Limbo0x01/htb-methodology-mcp/main/install.sh | sh
```

**Windows (PowerShell):**
```powershell
irm https://raw.githubusercontent.com/Limbo0x01/htb-methodology-mcp/main/install.ps1 | iex
```

Restart your agent — the `search_methodology` tool appears in its tool list. Re-running is
safe; it never overwrites a config it can't read, and it preserves your other MCP servers.

Add `--skip-model` to the command to skip the one-time model download:
`... | sh -s -- --skip-model`.

## The embedding model (why it's downloaded)

To search by *meaning* ("numeric id in URL returns other users' data" ≈ "IDOR"), both the
cards and your query are turned into vectors by an embedding model —
**`BAAI/bge-large-en-v1.5`** (~1.3 GB). The card vectors are precomputed and shipped in the
package, so the model is only needed to embed **your query**. The installer downloads it once
(cached in uv/fastembed's cache); after that, searches are offline and instant. Without the
model there's no semantic search — only exact string matching, which misses paraphrases.

## Manual install (if you prefer)

Needs [`uv`](https://docs.astral.sh/uv/). Add this to your agent's MCP config
(`mcpServers` key for Claude Desktop / Cursor / Windsurf):

```jsonc
{
  "mcpServers": {
    "htb-methodology": {
      "command": "uvx",
      "args": ["--from", "git+https://github.com/Limbo0x01/htb-methodology-mcp", "htb-methodology-mcp"]
    }
  }
}
```

Or via a CLI:
```sh
claude   mcp add        htb-methodology -s user  -- uvx --from git+https://github.com/Limbo0x01/htb-methodology-mcp htb-methodology-mcp
opencode mcp add --global htb-methodology        -- uvx --from git+https://github.com/Limbo0x01/htb-methodology-mcp htb-methodology-mcp
```

> If your agent reports it can't find `uvx`, it isn't on the PATH the app launches with. Use
> the absolute path to `uvx` (`which uvx` / `where.exe uvx`) as `command`.

## Options
- `HTB_METHKB_EXCLUDE="cap,active"` — hide those source machines' own cards, so the tool can't
  leak the writeup of the box you're currently solving. Optional; default shows everything.

## Verify it works
```bash
printf '%s\n' \
  '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{}}' \
  '{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"search_methodology","arguments":{"query":"writable script run by root as cron","limit":3}}}' \
  | uvx --from git+https://github.com/Limbo0x01/htb-methodology-mcp htb-methodology-mcp
```

## Adding more data later

The whole dataset is two files in `htb_methodology_mcp/`: `cards.json` (the cards) and
`vectors.npy` (their embeddings). To add your own cards:

1. Copy `htb_methodology_mcp/cards.json` and append your cards. Each card is an object with
   `vuln_class` (required) and any of `signal`, `recon_cues`, `how_to_test`, `exploit`,
   `payoff`, `tools`, `phase`, `machine_name`. (Or make a `.jsonl`, one card per line.)
2. Re-embed and rewrite both files:
   ```sh
   uv run --with fastembed --with numpy python scripts/build_vectors.py my_cards.json
   ```
3. Commit & push (or re-run the installer) and everyone who installs gets the new data.

No Qdrant, no server, no re-indexing step — just regenerate the two files.

## Note on content
The cards are generalized methodology derived from 0xdf's public HTB writeups.
