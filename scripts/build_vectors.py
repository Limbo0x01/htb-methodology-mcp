#!/usr/bin/env python3
"""Rebuild the bundled search index from your own cards — this is how you add more data.

Input is a `.jsonl` (one card per line) OR a `.json` array of cards. Per card:
  vuln_class (required), signal, recon_cues[], how_to_test, exploit, payoff,
  tools[], phase, machine_name  (machine_name is only a source tag for exclude-self).

To extend the shipped set: copy htb_methodology_mcp/cards.json, append your cards, then:
  uv run --with fastembed --with numpy python scripts/build_vectors.py my_cards.json
It rewrites htb_methodology_mcp/{cards.json,vectors.npy}. Commit & push (or re-run the
installer) and everyone gets the new data. No Qdrant, no server — just these two files.
"""
import json
import sys
from pathlib import Path

import numpy as np
from fastembed import TextEmbedding

OUT = Path(__file__).resolve().parent.parent / "htb_methodology_mcp"
FIELDS = ("machine_name", "vuln_class", "phase", "signal", "recon_cues", "how_to_test",
          "exploit", "payoff", "tools")


def embed_text(c: dict) -> str:  # must match backend/index_methkb.card_embed_text
    parts = [c.get("vuln_class", "")]
    if c.get("signal"):
        parts.append(f"Signal: {c['signal']}")
    if c.get("recon_cues"):
        cues = c["recon_cues"]
        parts.append("Cues: " + ("; ".join(cues) if isinstance(cues, list) else str(cues)))
    if c.get("how_to_test"):
        parts.append(f"Test: {c['how_to_test']}")
    if c.get("exploit"):
        parts.append(f"Exploit: {c['exploit']}")
    if c.get("payoff"):
        parts.append(f"Payoff: {c['payoff']}")
    return "\n".join(p for p in parts if p)


def load_cards(src: Path) -> list:
    raw = src.read_text(encoding="utf-8").strip()
    try:
        data = json.loads(raw)                       # a .json array
        return data if isinstance(data, list) else [data]
    except json.JSONDecodeError:
        return [json.loads(ln) for ln in raw.splitlines() if ln.strip()]  # .jsonl


def main():
    if len(sys.argv) != 2:
        sys.exit("usage: build_vectors.py <cards.json | cards.jsonl>")
    cards, texts = [], []
    for c in load_cards(Path(sys.argv[1])):
        if not c.get("vuln_class"):
            continue
        cards.append({k: c.get(k, [] if k in ("recon_cues", "tools") else "") for k in FIELDS})
        texts.append(embed_text(c))
    if not cards:
        sys.exit("no cards with a 'vuln_class' found")
    print(f"{len(cards)} cards; embedding with bge-large (CPU, downloads once)...")
    vecs = np.array(list(TextEmbedding("BAAI/bge-large-en-v1.5").embed(texts, batch_size=16)), dtype=np.float32)
    vecs /= np.linalg.norm(vecs, axis=1, keepdims=True) + 1e-12  # unit-norm -> dot == cosine
    np.save(OUT / "vectors.npy", vecs)
    (OUT / "cards.json").write_text(json.dumps(cards), encoding="utf-8")
    print(f"wrote {OUT / 'cards.json'} and vectors.npy {vecs.shape}")


if __name__ == "__main__":
    main()
