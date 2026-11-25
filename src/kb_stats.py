"""Print KB checks against the brief and chunk counts at both sizes.

    python src/kb_stats.py
"""
import re
from collections import Counter

from chunker import chunk_kb, parse_doc
from config import CHUNK_OVERLAP, CHUNK_SIZES, KB_DIR

CODE_RE = re.compile(r"\b(?:[A-Z]{2,4}(?:-[A-Z0-9]{1,6})+|0x[0-9A-F]{6,8})\b")


def main():
    docs = sorted(KB_DIR.glob("*.md"))
    words, codes, versions = 0, set(), Counter()
    for p in docs:
        meta, body = parse_doc(p)
        words += len(body.split())
        codes.update(CODE_RE.findall(body))
        versions[meta.get("doc_id")] += 1
    multi = [d for d, n in versions.items() if n > 1]
    print(f"documents: {len(docs)} (need >= 15)")
    print(f"body words: {words} (need 4,000-8,000)")
    print(f"distinct codes/IDs: {len(codes)} (need >= 10)")
    print(f"docs with old+new versions: {multi} (need >= 2)")
    for size in CHUNK_SIZES:
        ch = chunk_kb(KB_DIR, size, CHUNK_OVERLAP)
        print(f"chunk_size={size}: {len(ch)} chunks, overlap={round(size * CHUNK_OVERLAP)} tokens")


if __name__ == "__main__":
    main()
