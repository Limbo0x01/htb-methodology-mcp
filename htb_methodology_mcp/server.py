#!/usr/bin/env python3
"""Standalone MCP stdio server: `search_methodology` over 2,179 HTB technique cards.

Self-contained — no Qdrant, no database, no network. Cards + their bge-large vectors are
bundled next to this file; a query is embedded on first call (model downloads+caches once,
~1.3 GB) and matched by brute-force cosine (2,179 rows = instant). Transport is
newline-delimited JSON-RPC 2.0 on stdin/stdout (MCP stdio).

Env: HTB_METHKB_EXCLUDE="cap,active" hides those source machines' own cards (so the tool
can't leak the writeup of the box you're currently solving). Optional; default shows all.
"""
import json
import os
import sys
from pathlib import Path

# stdout is the JSON-RPC channel; any library print() would corrupt it. Keep the real stdout
# for protocol writes and send everything else (model download logs, etc.) to stderr.
_OUT = sys.stdout
sys.stdout = sys.stderr

_HERE = Path(__file__).resolve().parent
_cards = None
_vecs = None
_model = None


def _load_data():
    global _cards, _vecs
    if _cards is None:
        import numpy as np
        _cards = json.loads((_HERE / "cards.json").read_text())
        _vecs = np.load(_HERE / "vectors.npy")  # (N, 1024) float32, unit-norm
    return _cards, _vecs


def _embed_query(query: str):
    import numpy as np
    global _model
    if _model is None:
        from fastembed import TextEmbedding
        _model = TextEmbedding("BAAI/bge-large-en-v1.5")
    v = np.asarray(next(iter(_model.query_embed(query))), dtype=np.float32)
    return v / (np.linalg.norm(v) + 1e-12)


def _excluded():
    return {m.strip().lower() for m in os.environ.get("HTB_METHKB_EXCLUDE", "").split(",") if m.strip()}


def _search_methodology(args: dict) -> str:
    query = (args.get("query") or "").strip()
    if not query:
        return "Error: 'query' is required."
    limit = max(1, min(int(args.get("limit") or 6), 20))
    phase = (args.get("phase") or "").strip().lower()
    cards, vecs = _load_data()
    scores = vecs @ _embed_query(query)  # cosine, since both are unit-norm
    excl = _excluded()
    order = scores.argsort()[::-1]  # high to low
    picked = []
    for i in order:
        p = cards[i]
        if p["machine_name"].lower() in excl:
            continue
        if phase and (p.get("phase", "").lower() != phase):
            continue
        picked.append((float(scores[i]), p))
        if len(picked) >= limit:
            break
    if not picked:
        return f"No methodology cards for: {query!r}"
    lines = [f"{len(picked)} methodology card(s) for {query!r}:\n"]
    for i, (score, p) in enumerate(picked, 1):
        tools = ", ".join(p.get("tools", []) or [])
        cues = "; ".join(p.get("recon_cues", []) or [])
        block = (f"[{i}] {p.get('vuln_class', '?')}  ({p.get('phase', '')})  score={score:.3f}\n"
                 f"    signal: {p.get('signal', '')}\n")
        if cues:
            block += f"    cues: {cues}\n"
        block += (f"    test: {p.get('how_to_test', '')}\n"
                  f"    exploit: {p.get('exploit', '')}\n")
        if p.get("payoff"):
            block += f"    payoff: {p.get('payoff', '')}\n"
        if tools:
            block += f"    tools: {tools}\n"
        lines.append(block)
    return "\n".join(lines)


TOOLS = [{
    "name": "search_methodology",
    "description": (
        "Search a methodology KB distilled from 543 Hack The Box writeups into GENERALIZED, "
        "transferable technique cards (signal -> vuln_class -> how_to_test -> exploit -> payoff "
        "-> tools). Use it to recognize and exploit a vulnerability CLASS on a NEW target from "
        "what you OBSERVE during recon, instead of looking up a specific box's answer."
    ),
    "inputSchema": {
        "type": "object",
        "properties": {
            "query": {"type": "string", "description": "What you observe or want to exploit (e.g. 'numeric id in URL returns other users data', 'writable script run by root as cron', 'kerberos SPN service account')."},
            "limit": {"type": "integer", "description": "Max cards (1-20, default 6).", "default": 6},
            "phase": {"type": "string", "description": "Optional filter: recon|foothold|privesc|lateral|post."},
        },
        "required": ["query"],
    },
}]
_ALLOWED = {t["name"] for t in TOOLS}
SERVER_INFO = {"name": "htb-methodology", "version": "1.0.0"}
PROTOCOL_VERSION = "2024-11-05"


def send(msg: dict):
    _OUT.write(json.dumps(msg) + "\n")
    _OUT.flush()


def reply(req_id, result=None, error=None):
    msg = {"jsonrpc": "2.0", "id": req_id}
    if error is not None:
        msg["error"] = error
    else:
        msg["result"] = result
    send(msg)


def handle(req: dict):
    method = req.get("method")
    req_id = req.get("id")
    is_notification = "id" not in req
    if method == "initialize":
        reply(req_id, {"protocolVersion": PROTOCOL_VERSION, "capabilities": {"tools": {}}, "serverInfo": SERVER_INFO})
    elif is_notification and method and method.startswith("notifications/"):
        pass
    elif method == "ping":
        reply(req_id, {})
    elif method == "tools/list":
        reply(req_id, {"tools": TOOLS})
    elif method == "tools/call":
        params = req.get("params") or {}
        name = params.get("name")
        if name not in _ALLOWED:
            reply(req_id, {"content": [{"type": "text", "text": f"Unknown tool: {name}"}], "isError": True})
            return
        try:
            text = _search_methodology(params.get("arguments") or {})
            reply(req_id, {"content": [{"type": "text", "text": text}]})
        except Exception as e:  # never crash the server on one bad call
            reply(req_id, {"content": [{"type": "text", "text": f"search error: {type(e).__name__}: {e}"}], "isError": True})
    elif is_notification:
        pass
    else:
        reply(req_id, error={"code": -32601, "message": f"Method not found: {method}"})


def main():
    print("[htb-methodology mcp] ready on stdio", file=sys.stderr, flush=True)
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except json.JSONDecodeError:
            continue
        try:
            handle(req)
        except Exception as e:
            print(f"[htb-methodology mcp] handler error: {e}", file=sys.stderr, flush=True)


if __name__ == "__main__":
    main()
