"""Task 3(a): chunk the KB at both sizes, embed, and save a flat NumPy index with metadata.

    RECALLBOT_RUN_ID=r01 python src/index_kb.py

Writes, per chunk size S:
    index/kb_S.npy          float32 matrix (n_chunks x 384), L2-normalised
    index/kb_S_meta.jsonl   one metadata record per row (chunk_id, doc_id, section, version, dates, status, text)
    index/manifest.json     model, dimension, pooling, overlap, counts

Index choice: exact flat search. The KB has well under 100 chunks per size, so a full dot
product costs microseconds and gives exact recall; HNSW only pays off at >= ~100k vectors (Task 5b).
"""
import json

import numpy as np

from chunker import chunk_kb
from config import CHUNK_OVERLAP, CHUNK_SIZES, INDEX_DIR, KB_DIR
from embedder import embed, model_info


def index_text(c: dict) -> str:
    """Text that is embedded and BM25-indexed: a short header gives each chunk its document context."""
    return f"{c['title']} ({c['version']}) - {c['section']}\n{c['text']}"


def build():
    INDEX_DIR.mkdir(exist_ok=True)
    manifest = {"embedding": model_info(), "overlap_ratio": CHUNK_OVERLAP,
                "index_type": "flat (NumPy exact inner product)", "sizes": {}}
    for size in CHUNK_SIZES:
        chunks = [c.to_dict() for c in chunk_kb(KB_DIR, size, CHUNK_OVERLAP)]
        vecs = embed([index_text(c) for c in chunks], config="hybrid", session="index")
        np.save(INDEX_DIR / f"kb_{size}.npy", vecs)
        with open(INDEX_DIR / f"kb_{size}_meta.jsonl", "w", encoding="utf-8") as f:
            for c in chunks:
                f.write(json.dumps(c) + "\n")
        manifest["sizes"][str(size)] = {"chunks": len(chunks), "overlap_tokens": round(size * CHUNK_OVERLAP),
                                        "dim": int(vecs.shape[1]),
                                        "mean_tokens": round(sum(c["n_tokens"] for c in chunks) / len(chunks), 1)}
        print(f"size {size}: {len(chunks)} chunks -> index/kb_{size}.npy {vecs.shape}")
    (INDEX_DIR / "manifest.json").write_text(json.dumps(manifest, indent=2))
    print(json.dumps(manifest["embedding"]))


if __name__ == "__main__":
    build()
